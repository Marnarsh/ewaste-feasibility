"""Trusted-local feasibility register and bounded, single-writer orchestrator."""
from __future__ import annotations
import argparse
import csv
import hashlib
import io
import json
import math
import sqlite3
import uuid
from datetime import datetime, timezone, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parent
STATUSES = ['Backlog', 'Ready', 'In progress', 'Blocked', 'Awaiting approval', 'Awaiting external response', 'Under review', 'Complete', 'Rejected', 'Superseded']
KINDS = ['verified finding', 'supplier claim', 'estimate', 'engineering judgment', 'unvalidated hypothesis']
REGISTERS = ['assumptions', 'requirements', 'regulatory_requirements', 'patents', 'prospects', 'interviews', 'materials', 'suppliers', 'quotations', 'experiments', 'risks', 'decisions', 'financial_assumptions', 'milestones']
RESTRICTED = {'communication', 'purchase', 'sample', 'meeting', 'share_proprietary', 'confidential_upload', 'subscription', 'physical_test', 'legal_commitment'}
TRANSITIONS = {
 'Backlog': {'Ready','Blocked','Awaiting approval','Superseded'},
 'Ready': {'In progress','Blocked','Awaiting approval','Superseded'},
 'In progress': {'Under review','Blocked','Awaiting approval','Awaiting external response','Ready'},
 'Blocked': {'Ready','Superseded'}, 'Awaiting approval': {'Ready','Rejected','Superseded'},
 'Awaiting external response': {'Ready','Under review','Blocked','Superseded'},
 'Under review': {'Complete','Rejected','Ready','Blocked'}, 'Rejected': {'Ready','Superseded'},
 'Complete': {'Superseded'}, 'Superseded': set()}

def now(): return datetime.now(timezone.utc).isoformat()
def uid(prefix): return prefix + '-' + uuid.uuid4().hex[:12]
def digest(value): return hashlib.sha256(json.dumps(value, sort_keys=True).encode()).hexdigest()

class Platform:
    def __init__(self, path=ROOT / 'feasibility.db'):
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.db = sqlite3.connect(self.path, timeout=15)
        self.db.row_factory = sqlite3.Row
        self.db.execute('PRAGMA foreign_keys=ON')
        self.db.execute('PRAGMA journal_mode=WAL')
        self.db.executescript('''
        CREATE TABLE IF NOT EXISTS entities(id TEXT PRIMARY KEY, type TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS tasks(id TEXT PRIMARY KEY REFERENCES entities(id), title TEXT NOT NULL,
          dedup_key TEXT UNIQUE NOT NULL, agent TEXT NOT NULL, status TEXT NOT NULL DEFAULT 'Backlog',
          priority INTEGER NOT NULL, criteria TEXT NOT NULL, action TEXT NOT NULL DEFAULT 'research',
          amount REAL NOT NULL DEFAULT 0 CHECK(amount>=0), scope TEXT NOT NULL, result TEXT, created_at TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS dependencies(task_id TEXT REFERENCES tasks(id), depends_on TEXT REFERENCES tasks(id),
          PRIMARY KEY(task_id,depends_on), CHECK(task_id<>depends_on));
        CREATE TABLE IF NOT EXISTS sources(id TEXT PRIMARY KEY REFERENCES entities(id), title TEXT NOT NULL,
          url TEXT NOT NULL UNIQUE, publication_date TEXT, retrieved_at TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS evidence(id TEXT PRIMARY KEY REFERENCES entities(id), source_id TEXT NOT NULL REFERENCES sources(id),
          task_id TEXT NOT NULL REFERENCES tasks(id), fingerprint TEXT NOT NULL UNIQUE, evidence TEXT NOT NULL,
          interpretation TEXT NOT NULL, confidence TEXT NOT NULL, limitations TEXT NOT NULL, agent TEXT NOT NULL,
          kind TEXT NOT NULL, retrieved_at TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS links(from_id TEXT REFERENCES entities(id), to_id TEXT REFERENCES entities(id),
          relation TEXT NOT NULL, PRIMARY KEY(from_id,to_id,relation));
        CREATE TABLE IF NOT EXISTS approvals(id TEXT PRIMARY KEY REFERENCES entities(id), task_id TEXT NOT NULL REFERENCES tasks(id),
          scope TEXT NOT NULL, action TEXT NOT NULL, max_amount REAL NOT NULL CHECK(max_amount>=0), draft TEXT NOT NULL,
          status TEXT NOT NULL DEFAULT 'Pending', human_name TEXT, rationale TEXT, decided_at TEXT, consumed_at TEXT);
        CREATE TABLE IF NOT EXISTS executions(id TEXT PRIMARY KEY REFERENCES entities(id), task_id TEXT NOT NULL REFERENCES tasks(id),
          cycle_id TEXT NOT NULL, agent TEXT NOT NULL, mode TEXT NOT NULL, status TEXT NOT NULL, started_at TEXT NOT NULL,
          lease_until TEXT NOT NULL, ended_at TEXT, result_hash TEXT UNIQUE);
        CREATE TABLE IF NOT EXISTS cycles(id TEXT PRIMARY KEY, mode TEXT NOT NULL, started_at TEXT NOT NULL,
          deadline TEXT NOT NULL, max_tasks INTEGER NOT NULL, max_sources INTEGER NOT NULL, dispatched INTEGER NOT NULL DEFAULT 0);
        CREATE TABLE IF NOT EXISTS reviews(id TEXT PRIMARY KEY, task_id TEXT NOT NULL REFERENCES tasks(id),
          reviewer TEXT NOT NULL, accepted INTEGER NOT NULL, criteria_results TEXT NOT NULL, rationale TEXT NOT NULL, created_at TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS audit(id TEXT PRIMARY KEY, at TEXT NOT NULL, actor TEXT NOT NULL, event TEXT NOT NULL, payload TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS settings(key TEXT PRIMARY KEY,value TEXT NOT NULL);
        INSERT OR IGNORE INTO settings VALUES('spending_limit','0');
        INSERT OR IGNORE INTO settings VALUES('spent','0');
        INSERT OR IGNORE INTO settings VALUES('mode','production');
        ''')
        for table in REGISTERS:
            self.db.execute(f'''CREATE TABLE IF NOT EXISTS {table}(id TEXT PRIMARY KEY REFERENCES entities(id),
              title TEXT NOT NULL UNIQUE, status TEXT NOT NULL, owner TEXT NOT NULL, details TEXT NOT NULL, updated_at TEXT NOT NULL)''')
        self.db.commit()

    def rows(self, table):
        allowed = REGISTERS + ['tasks','sources','evidence','dependencies','links','approvals','executions','reviews','audit','cycles']
        if table not in allowed: raise ValueError('Unknown register')
        return [dict(r) for r in self.db.execute(f'SELECT * FROM {table}')]

    def audit(self, event, payload, actor='orchestrator'):
        self.db.execute('INSERT INTO audit VALUES(?,?,?,?,?)',(uid('AUD'),now(),actor,event,json.dumps(payload)))

    def entity(self, prefix, typ):
        ident = uid(prefix)
        self.db.execute('INSERT INTO entities VALUES(?,?)',(ident,typ))
        return ident

    def link(self, source, target, relation='supports'):
        self.db.execute('INSERT OR IGNORE INTO links VALUES(?,?,?)',(source,target,relation))

    def record(self, table, title, details, owner='orchestrator', status='Unvalidated'):
        if table not in REGISTERS: raise ValueError('Unknown register')
        old = self.db.execute(f'SELECT id FROM {table} WHERE title=?',(title,)).fetchone()
        if old: return old[0]
        ident = self.entity(table[:3].upper(),table)
        self.db.execute(f'INSERT INTO {table} VALUES(?,?,?,?,?,?)',(ident,title,status,owner,json.dumps(details),now()))
        self.audit('record_created',{'id':ident,'register':table})
        return ident

    def edit_record(self, table, ident, details, human_name):
        if table not in REGISTERS or not human_name.strip(): raise ValueError('Named human editor required')
        with self.db:
            old=self.db.execute(f'SELECT details FROM {table} WHERE id=?',(ident,)).fetchone()
            if not old: raise ValueError('Unknown record')
            self.db.execute(f'UPDATE {table} SET details=?,updated_at=? WHERE id=?',(json.dumps(details),now(),ident))
            self.audit('human_record_edit',{'id':ident,'before':json.loads(old[0]),'after':details},human_name)

    def task(self, title, agent, criteria=None, priority=50, action='research', amount=0, scope=None):
        if action not in RESTRICTED | {'research','simulation','draft'}: raise ValueError('Unknown action')
        if not math.isfinite(amount) or amount<0: raise ValueError('Invalid amount')
        key = ' '.join(title.lower().split())
        old=self.db.execute('SELECT id FROM tasks WHERE dedup_key=?',(key,)).fetchone()
        if old: return old[0]
        criteria=criteria or ['Primary sources and limitations documented','Uncertainties and next actions recorded']
        if not all(isinstance(c,str) and c.strip() for c in criteria): raise ValueError('Acceptance criteria required')
        ident=self.entity('TSK','tasks')
        self.db.execute('INSERT INTO tasks(id,title,dedup_key,agent,priority,criteria,action,amount,scope,created_at) VALUES(?,?,?,?,?,?,?,?,?,?)',
                        (ident,title,key,agent,priority,json.dumps(criteria),action,amount,scope or title,now()))
        self.audit('task_created',{'id':ident})
        return ident

    def dependency(self, task, parent):
        if self.db.execute('SELECT status FROM tasks WHERE id=?',(task,)).fetchone()[0] not in ['Backlog','Blocked']:
            raise ValueError('Dependencies locked after scheduling')
        ancestors={task}; frontier=[parent]
        while frontier:
            current=frontier.pop()
            if current==task: raise ValueError('Dependency cycle')
            if current in ancestors: continue
            ancestors.add(current)
            frontier += [r[0] for r in self.db.execute('SELECT depends_on FROM dependencies WHERE task_id=?',(current,))]
        self.db.execute('INSERT OR IGNORE INTO dependencies VALUES(?,?)',(task,parent))

    def deps_done(self, task):
        return not self.db.execute("SELECT 1 FROM dependencies d JOIN tasks t ON t.id=d.depends_on WHERE d.task_id=? AND t.status<>'Complete'",(task,)).fetchone()

    def get_task(self, ident):
        row=self.db.execute('SELECT * FROM tasks WHERE id=?',(ident,)).fetchone()
        if not row: raise ValueError('Unknown task')
        return dict(row)

    def authorization(self, task):
        if task['action'] not in RESTRICTED and task['amount']==0: return None
        row=self.db.execute("SELECT * FROM approvals WHERE task_id=? AND status='Approved' AND scope=? AND action=? AND max_amount>=? AND consumed_at IS NULL",
          (task['id'],task['scope'],task['action'],task['amount'])).fetchone()
        if not row: raise PermissionError('Exact human approval required')
        limit=float(self.db.execute("SELECT value FROM settings WHERE key='spending_limit'").fetchone()[0])
        spent=float(self.db.execute("SELECT value FROM settings WHERE key='spent'").fetchone()[0])
        if spent+task['amount']>limit: raise PermissionError('Spending limit exceeded')
        return row['id']

    def transition(self, ident, status):
        task=self.get_task(ident)
        if status not in TRANSITIONS[task['status']]: raise ValueError(f"Invalid transition {task['status']} -> {status}")
        if status in ['Ready','In progress','Complete'] and not self.deps_done(ident): raise ValueError('Dependencies incomplete')
        if status in ['Ready','In progress']: self.authorization(task)
        if status=='Complete':
            review=self.db.execute('SELECT * FROM reviews WHERE task_id=? ORDER BY created_at DESC LIMIT 1',(ident,)).fetchone()
            if not task['result'] or not review or not review['accepted']: raise ValueError('Accepted result and independent review required')
            checks=json.loads(review['criteria_results'])
            if set(checks)!=set(json.loads(task['criteria'])) or not all(v is True for v in checks.values()): raise ValueError('Acceptance criteria unmet')
        self.db.execute('UPDATE tasks SET status=? WHERE id=?',(status,ident))
        self.audit('task_transition',{'id':ident,'from':task['status'],'to':status})

    def request_approval(self, task_id, draft, max_amount=0):
        task=self.get_task(task_id)
        if max_amount<task['amount'] or not math.isfinite(max_amount): raise ValueError('Invalid ceiling')
        old=self.db.execute('SELECT id FROM approvals WHERE task_id=? AND scope=?',(task_id,task['scope'])).fetchone()
        if old: return old[0]
        ident=self.entity('APR','approvals')
        self.db.execute('INSERT INTO approvals(id,task_id,scope,action,max_amount,draft) VALUES(?,?,?,?,?,?)',
          (ident,task_id,task['scope'],task['action'],max_amount,draft))
        if task['status'] in ['Backlog','Ready','In progress']: self.transition(task_id,'Awaiting approval')
        self.audit('approval_requested',{'id':ident})
        return ident

    def decide_approval(self, ident, approved, human_name, rationale):
        if not human_name.strip() or not rationale.strip(): raise ValueError('Named human and rationale required')
        with self.db:
            row=self.db.execute('SELECT * FROM approvals WHERE id=?',(ident,)).fetchone()
            if not row or row['status']!='Pending': raise ValueError('Approval is not pending')
            self.db.execute('UPDATE approvals SET status=?,human_name=?,rationale=?,decided_at=? WHERE id=?',
              ('Approved' if approved else 'Rejected',human_name,rationale,now(),ident))
            self.audit('human_approval_decision',{'id':ident,'approved':approved,'rationale':rationale},human_name)

    def set_budget(self, amount, human_name, rationale):
        if not math.isfinite(amount) or amount<0 or not human_name.strip() or not rationale.strip(): raise ValueError('Explicit finite human budget required')
        with self.db:
            self.db.execute("UPDATE settings SET value=? WHERE key='spending_limit'",(str(amount),))
            self.audit('human_budget',{'limit':amount,'rationale':rationale},human_name)

    def refresh(self):
        for task in self.rows('tasks'):
            if task['status']=='Backlog' and self.deps_done(task['id']):
                try: self.transition(task['id'],'Ready')
                except PermissionError: self.transition(task['id'],'Awaiting approval')

    def dispatch(self, mode='native', max_tasks=3, max_sources=8, minutes=20, task_ids=None):
        if mode not in ['native','mock'] or not 1<=max_tasks<=15 or not 1<=max_sources<=20 or not 1<=minutes<=60:
            raise ValueError('Invalid bounded cycle')
        dbmode=self.db.execute("SELECT value FROM settings WHERE key='mode'").fetchone()[0]
        if (mode=='mock') != (dbmode=='mock'): raise ValueError('Mock execution requires isolated mock database')
        packets=[]
        with self.db:
            self.refresh()
            cycle=uid('CYC'); deadline=(datetime.now(timezone.utc)+timedelta(minutes=minutes)).isoformat()
            self.db.execute('INSERT INTO cycles VALUES(?,?,?,?,?,?,0)',(cycle,mode,now(),deadline,max_tasks,max_sources))
            active=self.db.execute("SELECT COUNT(*) FROM executions WHERE status='Running'").fetchone()[0]
            for task in sorted(self.rows('tasks'),key=lambda t:t['priority']):
                if len(packets)>=min(max_tasks,max(0,3-active)): break
                if task['status']!='Ready': continue
                if task_ids is not None and task['id'] not in task_ids: continue
                # Restricted actions remain human-executed: no connector can bypass this boundary.
                if task['action'] in RESTRICTED or task['amount']>0: continue
                self.transition(task['id'],'In progress')
                execution=self.entity('RUN','executions')
                self.db.execute('INSERT INTO executions(id,task_id,cycle_id,agent,mode,status,started_at,lease_until) VALUES(?,?,?,?,?,?,?,?)',
                  (execution,task['id'],cycle,task['agent'],mode,'Running',now(),deadline))
                packets.append({'execution_id':execution,'task':task,'max_sources':max_sources,'deadline':deadline,
                  'requirements':self.rows('requirements'),'assumptions':self.rows('assumptions'),
                  'existing_sources':self.rows('sources'),
                  'instructions':'Read AGENTS.md and agents/definitions.json. Return result schema from README. No nested agents or external actions.'})
            self.db.execute('UPDATE cycles SET dispatched=? WHERE id=?',(len(packets),cycle))
            self.audit('cycle_dispatched',{'cycle':cycle,'count':len(packets),'mode':mode})
        return packets

    def validate_result(self, result, task, max_sources):
        if result.get('agent')!=task['agent']: raise ValueError('Wrong responsible agent')
        if result.get('status') not in ['Under review','Blocked','Awaiting external response']: raise ValueError('Invalid result status')
        if not isinstance(result.get('summary'),str) or not result['summary'].strip(): raise ValueError('Summary required')
        findings=result.get('findings',[])
        if not isinstance(findings,list) or len(findings)>40: raise ValueError('Finding budget exceeded')
        if len({f.get('url') for f in findings if isinstance(f,dict) and str(f.get('url','')).startswith(('http://','https://'))})>max_sources:
            raise ValueError('Source budget exceeded')
        if result['status']=='Under review' and not findings: raise ValueError('Research result needs evidence')
        for f in findings:
            if not isinstance(f,dict): raise ValueError('Finding must be an object')
            for field in ['title','url','retrieved_at','evidence','interpretation','confidence','limitations','agent','kind']:
                if not isinstance(f.get(field),str) or not f[field].strip(): raise ValueError('Missing evidence field: '+field)
            if 'publication_date' not in f: raise ValueError('Publication date must be supplied or null')
            datetime.fromisoformat(f['retrieved_at'].replace('Z','+00:00'))
            if not f['url'].startswith(('https://','http://','document:')): raise ValueError('Source URL or document reference required')
            if f['kind'] not in KINDS or f['confidence'] not in ['high','medium','low']: raise ValueError('Invalid evidence classification')
            if f['agent']!=task['agent']: raise ValueError('Evidence agent mismatch')
            related=f.get('related_ids',[])
            if not related: raise ValueError('Requirement or assumption traceability required')
            for ident in related:
                row=self.db.execute('SELECT type FROM entities WHERE id=?',(ident,)).fetchone()
                if not row or row[0] not in ['requirements','assumptions','regulatory_requirements']: raise ValueError('Invalid evidence traceability')
        unresolved=result.get('unresolved',[])
        if not isinstance(unresolved,list) or len(unresolved)>20 or not all(isinstance(s,str) and s.strip() for s in unresolved): raise ValueError('Invalid unresolved questions')

    def import_result(self, result):
        fingerprint=digest(result)
        existing=self.db.execute('SELECT id FROM executions WHERE result_hash=?',(fingerprint,)).fetchone()
        if existing: return existing[0]
        with self.db:
            run=self.db.execute('SELECT * FROM executions WHERE id=?',(result.get('execution_id'),)).fetchone()
            if not run or run['status']!='Running': raise ValueError('No active execution')
            if datetime.fromisoformat(run['lease_until'])<datetime.now(timezone.utc): raise ValueError('Execution lease expired; recover and redispatch')
            task=self.get_task(run['task_id'])
            if task['status']!='In progress': raise ValueError('Task is not in progress')
            cap=self.db.execute('SELECT max_sources FROM cycles WHERE id=?',(run['cycle_id'],)).fetchone()[0]
            self.validate_result(result,task,cap)
            for f in result.get('findings',[]):
                src=self.db.execute('SELECT id FROM sources WHERE url=?',(f['url'],)).fetchone()
                if src: source=src[0]
                else:
                    source=self.entity('SRC','sources')
                    self.db.execute('INSERT INTO sources VALUES(?,?,?,?,?)',(source,f['title'],f['url'],f['publication_date'],f['retrieved_at']))
                fp=digest([f['url'],f['evidence'],f['interpretation']])
                old=self.db.execute('SELECT id FROM evidence WHERE fingerprint=?',(fp,)).fetchone()
                if old: ident=old[0]
                else:
                    ident=self.entity('EVD','evidence')
                    self.db.execute('INSERT INTO evidence VALUES(?,?,?,?,?,?,?,?,?,?,?)',
                      (ident,source,task['id'],fp,f['evidence'],f['interpretation'],f['confidence'],f['limitations'],f['agent'],f['kind'],f['retrieved_at']))
                self.link(ident,task['id'],'informs')
                for related in f['related_ids']: self.link(ident,related,'informs')
            self.db.execute('UPDATE tasks SET result=? WHERE id=?',(json.dumps(result),task['id']))
            self.transition(task['id'],result['status'])
            self.db.execute('UPDATE executions SET status=?,ended_at=?,result_hash=? WHERE id=?',('Finished',now(),fingerprint,run['id']))
            for uncertainty in result.get('unresolved',[]):
                follow=self.task('Resolve: '+uncertainty,task['agent'],priority=task['priority']+10)
                self.link(follow,task['id'],'follows_from')
            self.audit('result_imported',{'execution':run['id'],'hash':fingerprint})
        return run['id']

    def review(self, task_id, reviewer, checks, rationale):
        with self.db:
            task=self.get_task(task_id)
            if task['status']!='Under review' or reviewer==task['agent'] or not reviewer.strip(): raise ValueError('Independent reviewer required')
            if set(checks)!=set(json.loads(task['criteria'])) or not all(type(v)==bool for v in checks.values()) or not rationale.strip(): raise ValueError('Explicit criterion assessment required')
            accepted=all(checks.values())
            self.db.execute('INSERT INTO reviews VALUES(?,?,?,?,?,?,?)',(uid('REV'),task_id,reviewer,int(accepted),json.dumps(checks),rationale,now()))
            self.transition(task_id,'Complete' if accepted else 'Rejected')
            self.audit('independent_review',{'task':task_id,'accepted':accepted,'rationale':rationale},reviewer)

    def recover(self):
        recovered=[]
        with self.db:
            for run in self.rows('executions'):
                if run['status']=='Running' and datetime.fromisoformat(run['lease_until'])<datetime.now(timezone.utc):
                    self.db.execute("UPDATE executions SET status='Interrupted',ended_at=? WHERE id=?",(now(),run['id']))
                    if self.get_task(run['task_id'])['status']=='In progress': self.transition(run['task_id'],'Ready')
                    recovered.append(run['id'])
            self.audit('recovery',{'executions':recovered})
        return recovered

    def export_csv(self, table):
        rows=self.rows(table); stream=io.StringIO()
        if rows:
            writer=csv.DictWriter(stream,fieldnames=rows[0].keys()); writer.writeheader()
            # Prevent spreadsheet formula execution when CSVs are opened in office tools.
            for row in rows: writer.writerow({k:("'"+v if isinstance(v,str) and v[:1] in '=+-@\t\r' else v) for k,v in row.items()})
        return stream.getvalue()

    def report(self):
        tasks=self.rows('tasks'); evidence=self.rows('evidence'); sources={s['id']:s for s in self.rows('sources')}
        text=['# Preliminary e-waste feasibility report',f'Generated: {now()}',
          '**Decision: HOLD advancement; continue bounded research and compare simpler architectures.**',
          'Safety, regulatory viability and written downstream acceptance remain unvalidated mandatory gates. No Go conclusion is supported.',
          f'{len(evidence)} evidence records; {sum(t["status"]=="Complete" for t in tasks)} completed tasks of {len(tasks)}. Completion means desk-research acceptance, not product validation.',
          '## Findings']
        for e in evidence:
            s=sources[e['source_id']]
            text += [f"### {e['id']} — {s['title']}",f"Classification: {e['kind']}; confidence: {e['confidence']}; agent: {e['agent']}.",
              f"Source: [{s['title']}]({s['url']}); publication: {s['publication_date'] or 'not supplied'}; retrieved: {e['retrieved_at']}.",
              f"Evidence (paraphrase): {e['evidence']}",f"Interpretation: {e['interpretation']}",f"Limitations: {e['limitations']}"]
        for table in ['assumptions','risks','decisions','financial_assumptions','milestones']:
            text += ['## '+table.replace('_',' ').title()]
            for r in self.rows(table): text += [f"- {r['id']} — **{r['title']}** ({r['status']}): {r['details']}"]
        text+=['## Pending human approvals']
        for a in self.rows('approvals'):
            if a['status']=='Pending': text += [f"- {a['id']}: {a['scope']} (ceiling ${a['max_amount']:.2f}). Draft: {a['draft']}"]
        text+=['## Prioritized next actions']
        for t in sorted(tasks,key=lambda x:x['priority']):
            if t['status'] not in ['Complete','Superseded']: text += [f"- P{t['priority']} {t['id']}: {t['title']} — {t['status']}"]
        text+=['## Limits','Public desk research only. No customer interviews, supplier quotations, waste acceptance commitments, physical tests, legal opinions or freedom-to-operate opinion have been obtained. Vendor claims remain claims. Financial inputs are illustrative hypotheses. Native dispatch requires an active Codex session; the local app does not spawn agents or make paid API calls. Review identities are auditable local assertions, not authenticated credentials.']
        return '\n\n'.join(text)+'\n'

def main():
    parser=argparse.ArgumentParser(); parser.add_argument('--db',default=str(ROOT/'feasibility.db'))
    sub=parser.add_subparsers(dest='command',required=True)
    sub.add_parser('init'); sub.add_parser('report'); sub.add_parser('recover')
    dis=sub.add_parser('dispatch'); dis.add_argument('--tasks',type=int,default=3); dis.add_argument('--minutes',type=int,default=20)
    imp=sub.add_parser('import'); imp.add_argument('file')
    sub.add_parser('mock')
    args=parser.parse_args(); p=Platform(args.db)
    if args.command=='init':
        from seed import seed
        seed(p); print(p.path)
    elif args.command=='dispatch':
        directory=ROOT/'dispatch'; directory.mkdir(exist_ok=True)
        for packet in p.dispatch(max_tasks=args.tasks,minutes=args.minutes):
            file=directory/(packet['execution_id']+'.json'); file.write_text(json.dumps(packet,indent=2),encoding='utf-8'); print(file)
    elif args.command=='import': print(p.import_result(json.loads(Path(args.file).read_text(encoding='utf-8-sig'))))
    elif args.command=='recover': print(p.recover())
    elif args.command=='report':
        file=p.path.parent/'PRELIMINARY_REPORT.md'; file.write_text(p.report(),encoding='utf-8'); print(file)
    elif args.command=='mock':
        if p.rows('tasks'): raise ValueError('Mock requires an empty dedicated database')
        p.db.execute("UPDATE settings SET value='mock' WHERE key='mode'")
        req=p.record('requirements','Mock requirement',{'synthetic':True})
        p.task('Mock research','mock'); p.db.commit()
        packet=p.dispatch('mock')[0]
        result={'execution_id':packet['execution_id'],'agent':'mock','status':'Under review','summary':'Synthetic fixture only','unresolved':[],
          'findings':[{'title':'Mock source','url':'document:synthetic-fixture','publication_date':None,'retrieved_at':now(),'evidence':'Synthetic test data',
          'interpretation':'Not a research finding','confidence':'low','limitations':'Mock only','agent':'mock','kind':'unvalidated hypothesis','related_ids':[req]}]}
        p.import_result(result); p.review(packet['task']['id'],'mock-independent',{c:True for c in json.loads(packet['task']['criteria'])},'Synthetic fixture assertions passed')
        print('Mock cycle complete in '+str(p.path))

if __name__=='__main__': main()
