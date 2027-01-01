#!/usr/bin/env python3
"""Install, verify bytes/reuse, and exercise a fresh bilingual workspace."""
import json
import hashlib
import os
from pathlib import Path
import subprocess
import sys
import tempfile

from safe_install import fingerprint
from suite_config import EXPECTED_SKILLS


def check_fresh_install():
    source = Path(__file__).resolve().parents[1] / 'skills'
    with tempfile.TemporaryDirectory(prefix='mcm-install-check-') as temp:
        destination = Path(temp) / 'codex-home/skills'
        environment = os.environ.copy()
        environment['CODEX_HOME'] = str(destination.parent)
        environment['PYTHONDONTWRITEBYTECODE'] = '1'

        def installer(*arguments):
            response = subprocess.run([
                sys.executable, '-B', str(source.parent / 'scripts/install.py'), *arguments,
            ], cwd=temp, env=environment, check=True, capture_output=True, text=True)
            return json.loads(response.stdout)

        # Exercise the documented command and CODEX_HOME default from outside
        # the checkout, keeping the user's actual skill directory untouched.
        initial = installer('--check')
        if destination.exists():
            raise ValueError('--check unexpectedly created the destination')
        result = installer()
        if len(result['installed']) != len(EXPECTED_SKILLS):
            raise ValueError('Fresh install did not install every skill')
        for name in EXPECTED_SKILLS:
            if fingerprint(source / name) != fingerprint(destination / name):
                raise ValueError('Readback mismatch: ' + name)
        reused = installer('--destination', str(destination))
        if reused['installed'] or set(reused['reused']) != set(EXPECTED_SKILLS):
            raise ValueError('Identical install was not safely reused')
        query = subprocess.run([
            sys.executable, '-B', str(destination / 'mcm-modeling-library/scripts/query_models.py'),
            '--id', 'disc-knapsack', '--full',
        ], cwd=temp, check=True, capture_output=True, text=True)
        payload = json.loads(query.stdout)
        if payload.get('status') != 'MATCHES' or payload['results'][0]['id'] != 'disc-knapsack':
            raise ValueError('Installed model query returned the wrong card')
        workspace = Path(temp) / 'contest-project'
        initialized = subprocess.run([
            sys.executable, '-B', str(destination / 'mcm-suite/scripts/init_project.py'),
            '--root', str(workspace), '--year', '2027', '--mode', 'practice',
            '--problem', 'C', '--implementation', 'python',
        ], cwd=temp, check=True, capture_output=True, text=True)
        if json.loads(initialized.stdout).get('status') != 'INITIALIZED':
            raise ValueError('Installed initializer did not create the project')
        if not all((workspace / 'paper' / language).is_dir() for language in ('en', 'zh')):
            raise ValueError('Installed initializer did not create both paper workspaces')
        review = json.loads((workspace / 'verification/bilingual_review.json').read_text())
        if review.get('status') != 'INCOMPLETE':
            raise ValueError('Unreviewed bilingual workspace must remain incomplete')
        # Confirm that the installed, self-contained route table and optional
        # forecasting adapter work without access to the checkout or weights.
        project_file = workspace / 'contracts/problem.json'
        contract = json.loads(project_file.read_text())
        contract['tasks'] = [
            dict(id='F', kind='model', request='预测未来两周并说明区间，真实数字迟一周发布',
                 deliverables=['需求预测'], acceptance=['按可知时点验证'], dependencies=[],
                 method_facts={'pretrained_allowed':False}),
            dict(id='D', kind='model', request='三条运输路线按整车发运，中转仓周三停运',
                 deliverables=['排程'], acceptance=['逐日检查车次'], dependencies=['F'],
                 method_facts={'integer_decisions':True, 'divisible_flow':False}),
            dict(id='R', kind='analysis', request='比较正常和故障时的成本与延迟',
                 deliverables=['情景比较'], acceptance=['分别核算'], dependencies=['D'],
                 method_facts={'scenario_probabilities':False}),
            dict(id='M', kind='communication', request='给经理一页备忘录',
                 deliverables=['memo'], acceptance=['一页'], dependencies=['R']),
        ]
        project_file.write_text(json.dumps(contract), encoding='utf-8')
        screened = subprocess.run([
            sys.executable, '-B', str(destination / 'mcm-modeling-library/scripts/match_tasks.py'),
            '--root', str(workspace),
        ], cwd=temp, check=True, capture_output=True, text=True)
        plan = json.loads(screened.stdout)
        f, d, r, memo = plan['tasks']
        excluded = {c['card_id'] for task in [f, r] for route in task['routes']
                    for c in route['candidates'] if c['disposition']=='REJECTED'}
        if (not {'forecast','intervals','availability'} <= {x['topic'] for x in f['routes']}
                or not {'integer','transport'} <= {x['topic'] for x in d['routes']}
                or not {'ts-chronos3','opt-scenario-cvar'} <= excluded
                or memo['routes'] or f['affected_if_changed'] != ['D','R','M']):
            raise ValueError('Installed multi-task screening did not preserve task boundaries')
        ts = destination/'mcm-modeling-time-series'
        seasonal = subprocess.run([
            sys.executable, '-B', str(ts/'scripts/forecast_check.py'), str(ts/'assets/quarterly-example.json'),
        ], cwd=temp, check=True, capture_output=True, text=True)
        first = json.loads(seasonal.stdout)['rows'][0]
        if (first['last_known'],first['target_step'],first['seasonal']) != (7,9,24):
            raise ValueError('Installed forecast did not respect the publication delay')
        output_map = subprocess.run([
            sys.executable, '-B', str(destination / 'mcm-modeling-library/scripts/match_tasks.py'),
            '--outputs'], cwd=temp, check=True, capture_output=True, text=True)
        declared = json.loads(output_map.stdout)
        if (declared['future_event'][0]['topic'] != 'event-warning' or
                declared['first_occurrence'][0]['topic'] != 'first-occurrence'):
            raise ValueError('Installed output map confuses event alerts and first events')
        if (declared['observed_onset'][0]['topic'] != 'observed-onset' or
                declared['equilibrium_stability'][0]['topic'] != 'local-stability'):
            raise ValueError('Installed output map lost observed onset or stability')
        diagnostic = subprocess.run([
            sys.executable, '-I', '-B', '-c',
            "import sys;sys.path[:0]=sys.argv[1:];from panel_counts import audit_panel;"
            "from local_stability import local_stability;"
            "p=audit_panel([('Y','01',2,'a',1,2)],expected_regions=['X'],periods=[1,2],threshold=1);"
            "q=local_stability([[-2]],time='discrete',residual=0,residual_tol=0);"
            "print(p['status'],p['units_detail'][0]['status'],q['status'])",
            str(destination/'mcm-data-researcher/scripts'),
            str(destination/'mcm-modeling-numerical/scripts')],
            cwd=temp,check=True,capture_output=True,text=True)
        if diagnostic.stdout.strip()!='REVIEW first_seen_after_gap UNSTABLE':
            raise ValueError('Installed panel or stability diagnostic returned the wrong status')
        # All cases below are new, synthetic inputs. No original attachment or
        # machine-specific environment is available to the installed modules.
        sections = subprocess.run([
            sys.executable, '-B', str(destination/'mcm-modeling-library/scripts/intake.py'),
            '--breakdown','--text',
            'Make a model for the optimal number of parallel servers. '
            'Explicitly consider one server per incoming queue. '
            'Under what conditions is this more effective?'],
            cwd=temp,check=True,capture_output=True,text=True)
        row=json.loads(sections.stdout)['tasks'][0]
        drafts=row['draft_work']['tasks']
        if (len(drafts)!=3 or drafts[-1]['context_clauses']!=['C002']
                or 'sim-station-chain' not in drafts[0]['method_review']['direct']):
            raise ValueError('Lost an assignment, condition or local method')
        library=destination/'mcm-modeling-library'
        plan_text='为使总利润最大化，请分配两个车间的原料用量，合计不得超过60吨，每吨原料分别产生5元和8元的利润，总工时为100小时，分别每吨耗时2和3小时。原料可分割，允许小数。'
        plans=Path(temp)/'resource.json'
        plans.write_text(json.dumps([
            dict(text=plan_text),
            dict(text=plan_text.replace('原料可分割，允许小数','原料只允许整批，必须取整')),
            dict(text=plan_text,kind='communication')],ensure_ascii=False),encoding='utf-8')
        plan_check=subprocess.run([sys.executable,'-B',str(library/'scripts/intake.py'),
            '--file',str(plans),'--breakdown','--related'],cwd=temp,check=True,capture_output=True,text=True)
        unit_rows=json.loads(plan_check.stdout)['tasks']
        if (len(unit_rows)!=3 or unit_rows[-1]['comparison_order'] or unit_rows[-1]['work_review']!='COMMUNICATION'
                or any(not q.get('resource_review') or q['declared_facts'] or not q['comparison_order']
                       or q['comparison_order'][0]['card_id']!=target
                       or q['comparison_order'][0]['disposition']!='CONDITIONAL'
                       for q,target in zip(unit_rows[:2],['opt-lp','opt-milp']))):
            raise ValueError('Resource domain changed or editorial scope was lost after installation')
        center=subprocess.run([sys.executable,'-B','-c',
            "import sys;sys.path.insert(0,sys.argv[1]);"
            "from reference_center import reference_center;from path_limits import path_limits;"
            "p=[[40,40],[30,33]];z=reference_center(p,primary_limit=2);"
            "print(z['status'],z['path'],z['maximum'],path_limits(z['path'],p,[2,2])['status'])",
            str(destination/'mcm-modeling-time-series/scripts')],cwd=temp,check=True,capture_output=True,text=True)
        if center.stdout.strip()!='SCENARIO [38.0, 38.0] 8.0 INCOMPATIBLE':
            raise ValueError('Reference scenario or hard joint limits changed after installation')
        compared=subprocess.run([
            sys.executable,'-B',str(library/'scripts/reconcile.py'),
            '--file',str(library/'assets/reader-question.txt'),
            '--reader',str(library/'assets/reader-example.json')],
            cwd=temp,check=True,capture_output=True,text=True)
        record=json.loads(compared.stdout)
        if (record.get('by_status')!={'SAME_FIRST':1}
                or not record['tasks'][0]['checks_for_decision']
                or record['tasks'][0]['screen_order'][0]!='stat-all-distinct'
                or record['tasks'][0]['reader_order'][0]['state']!='CONDITIONS_OPEN'):
            raise ValueError('Installed independent reading changed the initial screen or lost a condition')
        kernel = subprocess.run([
            sys.executable, '-I','-B','-c',
            "import sys; sys.path[:0]=sys.argv[1:];"
            "from distinct_bounds import distinct_bounds; from report_odds import report_odds;"
            "from station_chain import station_chain; from benefit_account import benefit_account;"
            "from protected_slots import protected_slots; from stable_paths import hourly_path;"
            "from gapped_hours import gapped_hours; from share_guard import share_guard;"
            "from commuter import commuter_path;"
            "assert commuter_path([1.]*672,5)['kind_support']==[8]*48;"
            "assert distinct_bounds(3,[.5,.5])['distinct']==[0,0];"
            "assert report_odds(0,0,0,0,1)['wrong_given_positive'] is None;"
            "assert station_chain(2,[2],[1])['status']=='UNSTABLE';"
            "assert benefit_account([100],[.2],[.25],[1e6])['difference']==25;"
            "assert protected_slots([9,8,6,5],[1,1,2,3],2)['protected']==6;"
            "assert hourly_path([1.]*673)['path']==[1.]*48;"
            "assert gapped_hours([None]+[0.]*671)['support'][0]==27;"
            "assert share_guard(range(0,16,2),41,point_limit=2)['point_bound']==2;"
            "print('KERNELS_OK')",
            *[str(destination/('mcm-modeling-'+s)/'scripts') for s in
              ('statistics','simulation','optimization','time-series')]],
            cwd=temp,check=True,capture_output=True,text=True)
        if kernel.stdout.strip()!='KERNELS_OK':
            raise ValueError('Reference kernels unavailable after fresh installation')
        verifier = destination/'mcm-result-verifier'
        selection = subprocess.run([
            sys.executable, '-I', '-B', '-c',
            "import sys;sys.path.insert(0,sys.argv[1]);from decision_checks import review_bounds;"
            "print(review_bounds([2,1,1],[0,1,None],2)['expected_yield_bounds'])",
            str(verifier/'scripts')], cwd=temp, check=True, capture_output=True, text=True)
        if selection.stdout.strip()!='[0.5, 1.0]':
            raise ValueError('Installed review checker failed an unresolved tie')
        note=Path(temp)/'statement.txt'
        note.write_text('Hold age fixed at 21 years. Estimate future demand.\n'
                        '2. Prepare a one-page briefing note.',encoding='utf-8')
        located=subprocess.run([
            sys.executable,'-B',str(destination/'mcm-modeling-library/scripts/task_scope.py'),str(note)
        ],cwd=temp,capture_output=True,text=True,check=True)
        coverage=json.loads(located.stdout)
        if (len(coverage['review_ids'])!=3 or 'audience'not in coverage['clauses'][-1]['flags']
                or not coverage['locator_sha256']):
            raise ValueError('The installed locator lost conditions or audience')
        panel=Path(temp)/'clock.csv'
        panel.write_text('unit,origin,available,target,released,role,actual,baseline,candidate\n'
                         'A,0,0,1,1,validation,3,2,3\nA,1,1,2,2,validation,3,2,3\n'
                         'A,2,2,3,3,validation,3,2,3\nA,3,3,4,4,test,1,1,3\n',encoding='utf-8')
        command=[sys.executable,'-B',str(verifier/'scripts/forecast_stability.py'),str(panel),'--locked-at','3']
        tested=json.loads(subprocess.run(command,cwd=temp,check=True,capture_output=True,text=True).stdout)
        choice=tested['by_horizon'][0]
        if choice['weight']!=1 or choice['test_selected']['origin_gain']!=-2:
            raise ValueError('The installed forecaster rewrote a held-out loss')
        guarded=json.loads(subprocess.run(command+['--require-unit-robustness'],cwd=temp,
                                check=True,capture_output=True,text=True).stdout)
        annual=guarded['by_horizon'][0]
        if (annual['weight']!=0 or not guarded['require_unit_robustness'] or
                'NO_UNIT_REPLICATION' not in annual['validation'][-1]['reasons']):
            raise ValueError('A single series passed a multi-unit check')
        # Standard-library examples also work without the caller's PYTHONPATH.
        exercises=subprocess.run([
            sys.executable,'-I','-B','-c',
            "import sys;sys.path[:0]=sys.argv[1:];from route_work import speed_exit;"
            "from path_forecast import bounded_path;from calendar_paths import weekly_guard;"
            "from share_account import share_account;from delivery_cut import delivery_cut;"
            "a=speed_exit(12,25,.2,reference=[12,8,100,.05]);"
            "b=bounded_path([1,2]*7,2,5);c=weekly_guard(list(range(168))*4);"
            "d=delivery_cut([8,9],[6,7],[[8,1],[9,0]]);"
            "e=share_account({'A':[2,4]},{'A':[3,4]},disjoint=True);"
            "print(a,b['path'][0],c['chosen'],d['shortfall'],e['within'])",
            *(str(destination/('mcm-modeling-'+k)/'scripts')for k in
                ('mechanisms','time-series','statistics','discrete'))],
            cwd=temp,capture_output=True,text=True,check=True)
        if exercises.stdout.strip()!='8.0 1.0 weekly 6.0 0.25':
            raise ValueError('Unexpected result after moving the self-contained examples')
        queue=subprocess.run([
            sys.executable,'-I','-B','-c',
            "import sys;sys.path.insert(0,sys.argv[1]);from merge_queue import merge_queue;"
            "a=merge_queue([[4,4]],[[4,4]],[[1,0],[0,1]],[[1,4]],[0,0]);"
            "print(int(a['pending'][-1]))",
            str(destination/'mcm-modeling-simulation/scripts')],
            cwd=temp,capture_output=True,text=True,check=True)
        if queue.stdout.strip()!='6':
            raise ValueError('The installed receiving queue lost its residual')
        library = destination/'mcm-modeling-library'
        solo = subprocess.run([
            sys.executable, '-B', str(library/'scripts/intake.py'), '--file',
            str(library/'assets/intake-example.json')], cwd=temp, check=True,
            capture_output=True, text=True)
        branch, check_only = json.loads(solo.stdout)['tasks']
        if (branch['forecast_review']!='BRANCHES' or check_only['work_review']!='REUSE'
                or check_only['comparison_order']):
            raise ValueError('The installed screen changed a branch or started new work on a frozen result')
        related = subprocess.run([
            sys.executable, '-B', str(library/'scripts/intake.py'), '--file',
            str(library/'assets/intake-example.json'), '--related', '--brief'],
            cwd=temp, check=True, capture_output=True, text=True)
        if ('每个分支' not in related.stdout or '按原口径复核' not in related.stdout or
                '相似问法' not in related.stdout or branch['forecast_mode'] != 'conditional'):
            raise ValueError('The isolated query failed to distinguish branches, reading and review')
        rate_questions = Path(temp)/'rate-operations.json'
        rate_questions.write_text(json.dumps([
            {'id':'I','text':'We recorded velocity every second. Estimate the net displacement and repeat at half the spacing.'},
            {'id':'D','text':'We recorded velocity every second. Estimate acceleration at the midpoint from two symmetric readings.'},
            {'id':'X','text':'We recorded velocity every second. Estimate the net displacement and repeat at half the spacing.',
             'method_facts':{'observation_grid':False}},
            {'id':'Q','text':'One clerk, Poisson arrivals, exponential service. At most four may wait, further arrivals are rejected. What is the loss rate?'},
        ]),encoding='utf-8')
        operations = subprocess.run([
            sys.executable,'-B',str(library/'scripts/intake.py'),'--file',str(rate_questions),
            '--breakdown','--related'],cwd=temp,check=True,capture_output=True,text=True)
        def identifiers(r):
            return [v['card_id']for v in r['comparison_order']]
        a,b,c,d = json.loads(operations.stdout)['tasks']
        if (identifiers(a)[:1] != ['num-quadrature'] or
                identifiers(b)[:1] != ['num-finite-difference'] or
                'num-quadrature' not in c.get('operation_conflicts',{}) or
                'num-quadrature' in identifiers(c) or
                'num-quadrature' in [e['card_id']for e in c['related_questions']] or
                'sim-mm1' in identifiers(d) or 'sim-finite-capacity' not in identifiers(d)):
            raise ValueError('Installed screen lost an operator, a denied premise or a capacity limit')
        independent = subprocess.run([
            sys.executable,'-B',str(library/'scripts/intake.py'),'--text',
            'Mass is 4 kg. Initial speed is 8 m/s. A constant 3 N opposes motion. Find when the speed first falls to 2 m/s.',
            '--compare',str(library/'assets/independent-example.json'),'--breakdown'],
            cwd=temp,check=True,capture_output=True,text=True)
        inspected=json.loads(independent.stdout)
        tested=inspected['tasks'][0]
        if (not tested['draft_work']['tasks'] or tested['independent_review'][0]['independent']['method']!='mech-ode-ivp'
                or not tested['independent_review'][0]['card']['mathematics'] or
                inspected['independent_source_sha256']!=hashlib.sha256((library/'assets/independent-example.json').read_bytes()).hexdigest()):
            raise ValueError('The installed proposal check lost a source, method, or mathematical relation')
        boundary = subprocess.run([
            sys.executable, '-I', '-B', '-c',
            "import sys;sys.path[:0]=sys.argv[1:];from phase_bridge import phase_bridge;"
            "from steady_bar import steady_bar;from fluid_wait import fluid_wait;"
            "from cutoff_rule import select_cutoff;"
            "a=steady_bar([[1,2,0],[2,2,8],[1,2,0]],0,0);"
            "b=fluid_wait([[3,0,0,10],[2,6,6,2],[4,0,0,4]],4);"
            "c=select_cutoff([(5,1),(5,0),(4,0)],[5,4],cap=2,fp_cost=1,fn_cost=3);"
            "d=phase_bridge([1,10,1,11,1,9,1,12,1,0],horizon=2,period=2,cycles=5,tau=20,floor=0);"
            "print(a['maximum']['temperature'],b['area'],c['policy']['cutoff'],d['median_peak'],d['quantile_peak'])",
            *(str(destination/('mcm-modeling-'+k)/'scripts') for k in
                ('mechanisms','simulation','statistics','time-series'))],
            cwd=temp, check=True, capture_output=True, text=True)
        if boundary.stdout.strip()!='6.0 16.0 5.0 10.0 11.0':
            raise ValueError('Installed heat, queue, capacity, or peak terms failed hand calculations')
        paired = Path(temp)/'answer-check'
        paired.mkdir()

        def place(name, body):
            data = body.encode('utf-8')
            (paired/name).write_bytes(data)
            return dict(path=name, sha256=hashlib.sha256(data).hexdigest())

        review_plan = place('plan.json',json.dumps(dict(criteria=[dict(id='T',expectation='total')])))
        docs = {k:dict(**place(k+'.md',text),language=k) for k,text in
                [('en','The measured sum is 6.'), ('zh','该组实测合计为 6。')]}
        evidence = dict(sum=place('total.csv','a,b,total\n1,5,6\n'))
        anchors = dict(en=dict(document='en',at=1,text='measured sum is 6'),
                       zh=dict(document='zh',at=1,text='实测合计为 6'))
        answer = dict(id='T', state='answered', answer='Six', boundary='One sample',
                      evidence=['sum'],locations=anchors)
        place('map.json',json.dumps(dict(plan=review_plan,documents=docs,sources=evidence,answers=[answer])))
        args = [sys.executable,'-B',str(verifier/'scripts/verify_answer_map.py'),
                '--root',str(paired),'--manifest','map.json']
        complete = subprocess.run(args,cwd=temp,check=True,capture_output=True,text=True)
        if json.loads(complete.stdout)['linked']!=1:
            raise ValueError('A valid answer was not located')
        place('zh.md','该组实测合计为 7。')
        drift = subprocess.run(args,cwd=temp,capture_output=True,text=True)
        if drift.returncode!=2 or json.loads(drift.stderr)['status']!='ERROR':
            raise ValueError('A changed paper passed a stale bilingual check')
        estimates = subprocess.run([
            sys.executable, '-I', '-B', '-c',
            "import sys;sys.path[:0]=sys.argv[1:];from empirical_summary import empirical_summary;"
            "from group_estimates import stratified_fraction,competing_incidence;"
            "from single_period import single_period;from risk_set import risk_set;"
            "p=stratified_fraction([(100,20,2),(900,20,4)]);"
            "i=competing_incidence([2,2,5,6],[1,2,0,2],5);"
            "s=risk_set([2,2,5,6],[True,False,False,False],5);"
            "q=single_period([1,3,9,10],3,1);"
            "a=empirical_summary([1,3,9,10]);"
            "print(round(p['estimate'],3),i['cumulative'],s['survival'],q['chosen'],a['quantiles'][1])",
            str(destination/'mcm-modeling-statistics/scripts'),
            str(destination/'mcm-modeling-optimization/scripts')],
            cwd=temp, check=True, capture_output=True, text=True)
        if estimates.stdout.strip()!='0.19 [0.25, 0.25] 0.75 9.0 6.0':
            raise ValueError('The installed denominator or loss examples disagree with hand calculations')
        overlap = subprocess.run([
            sys.executable,'-I','-B','-c',
            "import sys;sys.path.insert(0,sys.argv[1]);from previous_windows import compare_windows;"
            "v=lambda a,b:dict(source='public',sha256='a'*64,unit='u',target='load',clock='h',start=a,end=b);"
            "s=compare_windows([v(0,24),v(24,48)],[v(0,48),v(48,96),v(1,49)]);"
            "print(s['shared'],s['exact'],s['rows'][0]['status'],s['rows'][2]['shared_ticks'])",
            str(verifier/'scripts')],cwd=temp,check=True,capture_output=True,text=True)
        if overlap.stdout.strip()!='2 0 FULLY_COVERED 47':
            raise ValueError('Cross-run target overlap was missed after installation')
        horizons = subprocess.run([
            sys.executable,'-I','-B','-c',
            "import sys;sys.path[:0]=sys.argv[1:];from levels import change_path;"
            "from forecast_stability import evaluate;"
            "r=change_path([100]*504+[50]*168,4);"
            "d=[dict(unit='a',origin=i,available=i,target=i+3,released=i+3,role='validation',"
            "actual=0,baseline=3 if i<=2 else 0,candidate=0 if i<=2 else 1) for i in (0,1,2,5,9)];"
            "a=evaluate(d,locked_at=12,weights=[0,1],require_window_robustness=True)['by_horizon'][0];"
            "print(r['days_used'],r['sustained'],round(r['factor'],2),a['selection'],"
            "a['validation'][1]['diagnostic']['min_without_window'])",
            str(destination/'mcm-modeling-time-series/scripts'),str(verifier/'scripts')],
            cwd=temp,check=True,capture_output=True,text=True)
        if horizons.stdout.strip()!='7 True 0.6 KEEP_BASELINE -1.0':
            raise ValueError('Clock or overlap check changed after installation')
        # Require the installed JSON coefficients, not the source checkout or a service.
        text_probe = Path(temp)/'short-tasks.json'
        text_probe.write_text(json.dumps([
            dict(text='We have several teams with different numbers of votes, and a proposal needs a fixed threshold. Give each team the fraction of orders in which their arrival first passes the threshold.'),
            dict(text='请将已决定的馆藏存放方案整理成会议纪要，保留日期，不加新的结论。'),
            dict(text='The gridded cap has two radii. Pack spheres with disjoint interiors inside a solid. Determine the maximum volume fraction. Determine how many balls are required to reach a coverage threshold.'),
            dict(text='Please verify the following quote for consistency. “Find the lowest cost path through all stations.”'),
            dict(text='At 15, 18 and 21 degrees our instrument reads 9.2, 9.7 and 10.1 cm. Estimate the slope at 18 degrees using the measurements on either side.'),
            dict(text='Determine when two vehicles on these paths are too close for the first time.'),
        ]),encoding='utf-8')
        command=[sys.executable,'-B',str(library/'scripts/intake.py'),'--file',str(text_probe),'--breakdown']
        installed=json.loads(subprocess.run(command,cwd=temp,check=True,capture_output=True,text=True).stdout)
        for key,file in [('delivery_type_sha256','delivery-type.json'),('transfer_weights_sha256','transfer-weights.json')]:
            expected=hashlib.sha256((library/'assets'/file).read_bytes()).hexdigest()
            if plan[key]!=expected or installed[key]!=expected:
                raise ValueError('Installed classifier table changed')
        vote,note,packing,proof,slope,joint=installed['tasks']
        direct = vote.get('operator_review', {})
        if (direct.get('card_id')!='game-weighted-voting' or direct.get('strength')!='direct'
                or len(direct.get('fragments',[])) < 5
                or any(vote['request'][p['start']:p['end']]!=p['text'] for p in direct['fragments'])
                or vote['comparison_order'][0]['card_id']!='game-weighted-voting'
                or slope.get('transfer_review',{}).get('proposal')!='num-finite-difference'
                or slope['comparison_order'][0]['card_id']!='num-finite-difference'
                or slope['comparison_order'][0].get('limited_to')!='language_association'
                or not any(v['test']=='joint_event' and v['basis']=='CHECK_ONLY' and not v['confirmed']
                           for t in joint['draft_work']['tasks'] for v in t['method_review'].get('output_tests',[]))
                or vote['comparison_order'][0]['disposition']!='CONDITIONAL'
                or note['work_review']!='COMMUNICATION' or proof['work_review']!='REUSE'
                or note['comparison_order'] or proof['comparison_order']
                or not packing['draft_work']['shared_mechanisms']
                or packing['draft_work']['shared_mechanisms'][0]['card_id']!='opt-sphere-cover'):
            raise ValueError('Moved package lost its routing, quoted scope or geometry check')
        # The secondary reading must use installed siblings, preserve a
        # literal relation, and never grant a missing permission.
        few = destination/'mcm-method-retriever/scripts/target_review.py'
        wording = ('From the measured input and the previous hidden state compute the next two steps of '
                   'h(t)=tanh(x(t)+0.5h(t−1)), starting from h(0)=0.')
        probe = subprocess.run([sys.executable, '-I', '-B', str(few), '--text', wording],
                               cwd=temp,check=True,capture_output=True,text=True)
        notes = json.loads(probe.stdout)['tasks'][0]
        if (notes['confirmed'] or notes['status']!='CHECK_ONLY' or len(notes['checks'])!=1
                or notes['checks'][0]['card_id']!='ml-rnn'
                or not all(wording[f['start']:f['end']]==f['text'] for f in notes['checks'][0]['fragments'])):
            raise ValueError('The supplemental reading lost its scope or the installed method library')
        trial = subprocess.run([sys.executable, '-I', '-B', str(few.with_name('specialist.py')), '--text', wording],
                               cwd=temp,check=True,capture_output=True,text=True)
        alternative = json.loads(trial.stdout)['tasks'][0]
        if (alternative['conditional_first']!='ml-rnn' or alternative['disposition']!='CONDITIONAL'
                or alternative['raw_order']!=notes['original_order'] or alternative['confirmed']):
            raise ValueError('The independent conditional comparison failed after relocation')
        annual = subprocess.run([
            sys.executable, '-I', '-B', '-c',
            "import sys;sys.path[:0]=sys.argv[1:];from annual_issue import annual_issue;"
            "from path_ladder import path_ladder;from path_limits import path_limits;"
            "a=annual_issue(range(1980,2026),range(46),range(1982,2028),"
            "origin=2022,horizon=41,length=20,period=7,point_limit=1.5,comparable_since=1980);"
            "b=path_ladder([],order=['last','blend'],expected_keys=[],horizon=41,locked_at=2022,panel=False);"
            "c=path_limits([1,4],[[2,5],[2,9]],[1,1]);"
            "print(a['delay'],a['forecasts']['cycle'][0],len(a['forecasts']['blend']),"
            "b['choice'],c['status'],c['conflict_leads'][0],c['minimum_common_increase'])",
            str(ts/'scripts'),str(verifier/'scripts')],cwd=temp,check=True,capture_output=True,text=True)
        if annual.stdout.strip()!='2 36.0 41 last INCOMPATIBLE 2 1.0':
            raise ValueError('Installed annual forecast lost its issue clock, limits or baseline fallback')
        studies = subprocess.run([
            sys.executable, '-I', '-B', '-c',
            "import sys;sys.path[:0]=sys.argv[1:];from contact_envelope import contact_envelope;"
            "from sphere_cover_bound import sphere_cover_bound;from corridor_flow import corridor_flow;"
            "a=contact_envelope((7,8),(.1,.2),(.5,6),(1,1),(.5,.5),(1,8,4),(.5,10,1.6,3,.6));"
            "b=sphere_cover_bound(2,[[0]*6],[],[[0,0,0,1]]);"
            "c=corridor_flow([[1,1,0,0]],[[1],[0],[0]],60,share=.5);"
            "print(a['feasible'],round(a['work_margin'],5),b['cap'],c['status'],round(c['mean_headway'],5))",
            *(str(destination/('mcm-modeling-'+x)/'scripts')for x in ('mechanisms','optimization','simulation'))],
            cwd=temp,check=True,capture_output=True,text=True)
        if studies.stdout.strip()!='True 2.0 1 DRAINED 1.6':
            raise ValueError('One of the three installed model kernels failed a hand check')
        # Independent runs on the installed files, outside the source tree.
        # Pin a change of objective, an audit-only boundary and a disabled method.
        menu = ('Select from the listed bundles. Each bundle has a cost and a list of members. '
                'Each member must be covered exactly once. Minimize total cost. '
                'Give the selected indices.\nBundle,charge,members\nX1,8,A B\nX2,5,B C\nX3,4,D A\nX4,7,B E')
        boundary_file = Path(temp)/'decisions170.json'
        boundary_file.write_text(json.dumps([
            dict(text=menu),dict(text=menu.replace('exactly once','at least once')),
            dict(text=menu+'\nOnly audit the approved schedule.'),
            dict(text=menu+'\nDo not use integer programming.')]),encoding='utf-8')
        checked = subprocess.run([sys.executable, '-B', str(library/'scripts/intake.py'), '--file',
            str(boundary_file),'--breakdown','--related'], cwd=temp,check=True,capture_output=True,text=True)
        a,b,c,d=json.loads(checked.stdout)['tasks']
        if (a.get('decision_structure',{}).get('name')!='partition'
                or b.get('decision_structure',{}).get('name')!='set_cover'
                or c['work_review']!='REUSE' or c['comparison_order']
                or 'opt-milp' not in d['excluded_methods']
                or 'opt-milp' in [m['card_id'] for m in d['comparison_order']]):
            raise ValueError('Installed selector lost a relation, a review or a veto')
        for group, program, expected in [
            ('physical', """
from label_span import label_span, periodic_check
from storage_chain import storage_chain
from profile_calibration import profile_calibration
from rational_calibration import support_gaps
g=label_span([[0,2,1],[2,0,2],[1,2,0]])
a=periodic_check([[1,2,1]],[(0,1,1)])
v=storage_chain([0,1,5],[[0,2,10]],[[-3,-2,2]],[[3],[0]],[1,1])
m=profile_calibration([1,2,3,4,5],[5,14,29,50,77],'power',(.4,4),(0,5),(0,8),
                      sigma=[1]*5,budget=.1,x_new=[6])
q=support_gaps([0,8,16,24,32,40,41,42,51,52,53,61,69,77],[45])
print(g['lower'],g['upper'],a['violations'],round(float(v['outflow'][2,0]),6),
      m['rank'],round(float(m['predictions'][0]),4),bool(m['outside'][0]),bool(q['local_gap'][0]))
""",'4 4 1 0.666667 3 110.0 True True'),
            ('calendar', """
from cohort_scores import cohort_scores
from path_challenge import challenge_paths
from bounded_panel import bounded_panel
from panel_scenarios import issue_scenarios
years=range(2000,2013)
x=[list(range(i,i+12))+[None]for i in (1,4,7)]
s=issue_scenarios(years,x,range(2001,2014),['a','b','c'],origin=2012,horizon=5,
                  length=12,bounds=(0,100),comparable_since=2000)
r=bounded_panel([a[:12]for a in x],s['scenario']['baselines']['last'],bounds=(0,100),delay=1,absolute_limit=0)
clock=[[i,i,t,t,t+1,t+1]for t in (0,1,2)for i in (1,2)]
q=cohort_scores(clock,[1,2]*3,[[.5,.5]]*6,[[.8,.2],[.2,.8]]*3,
                roster=[[i[0],i[2]]for i in clock],development=[9],scored_at=3)
b=challenge_paths([],candidate='trend',references=['last','recent'],expected_keys=[],horizon=5,locked_at=3)
print(s['delay'],r['steps'][0],r['point_bound'].max(),q['wins'],round(q['gains']['date'],2),b['status'])
""",'1 2 0.0 3 0.42 UNSCORED'),
            ('transfer', """
import numpy as np
from maturity_profile import maturity_profile
from domain_transfer import domain_transfer
t = np.array([2., 6., 6., 12., 24.])
y = 35*np.exp(.32*(1-np.sqrt(24/t)))
c = maturity_profile(t,y,[24,60],reference=24,exponent=.5,shape_bounds=(.01,1.2),
                     amplitude_bounds=(0,100),budget=.5)
b = domain_transfer(['a','b'], [[1,2,3],[2,3,3]],
                    [[[1,3,4],[2,3,4]], [[1,1,4],[2,3,4]]])
print(c['dof'],round(float(c['parameters'][1]),4),c['status'],
      b['primary']['status'],b['strongest']['status'])
""",'2 0.32 LIMITED WITHIN_LIMIT EXCESS'),
            ('changed_quantity', """
import numpy as np
from target_checks import rank_probability, coordinate
from cyclic_menu import cyclic_menu
from group_deadline import group_deadline
from count_bands import count_bands, score_bands
g=np.ones((3,2,2),dtype=bool)
g[-1,0,0]=False
a=cyclic_menu(np.ones((3,2),dtype=bool),[[0,5],[0,2],[0,1]],g)
b=group_deadline([[3,1],[2,3],[0,3],[1,2]],[1,1,2,2],2,1,8,together=True)
r=count_bands([2,3,4]*3,[3]*9,[3]*9,[4,7],[8,3])
e=score_bands([2,None],[(u['lower'],u['upper']) for u in r['rows']],['high','low'])
p=rank_probability([.6,.3,.3,.1],[1,1,0,0])
v=coordinate(.9,1.,l1=.15,l2=.5)
print(a['cost'],b['limit'],e['overall']['below'],e['overall']['scored'],p['probability'],v['coefficient'])
""",'1 3 1 1 0.875 0.5'),
            ('matured_issue', """
import numpy as np
from annual_references import annual_references
from bounded_panel import bounded_panel
from trend_check import trend_check
from panel_trend import panel_trend
from trajectory_budget import trajectory_budget
from guarded_issue import guarded_issue
x=np.arange(25.)[None,:]+np.arange(18.)[:,None]
f=annual_references(x,41,bounds=(0,120),delay=1)['forecasts']
b=bounded_panel(x,f['guard'],bounds=(0,120),delay=1)['path']
a=panel_trend(x,b,bounds=(0,120),delay=1)
q=trend_check(x,b,bounds=(0,120),delay=1,caps=(7,.75,.5,.4))
assert (q['bound']<=q['allowance']).all()
r=trajectory_budget([3.]*7,[6.]*7,{'now':[3.]*7},{'now':{'path':1.5}},bounds=(0,10))
p=dict(old=[3.]*4,other=[2.]*4,new=[1.]*4)
c=guarded_issue([],plan=[('u','g',5,9)],current=[dict(unit='u',region='g',available=9,forecasts=p)],
         references=['old','other'],candidate='new',horizon=4,origin=9)
print(len(f),q['steps'][-1],a['status'],round(r['fraction'],4),c['status'],c['choice'])
""",'9 42 SCENARIO 0.5 UNSCORED old')]:
            run = subprocess.run([sys.executable,'-I','-B','-c',
                'import sys;sys.path[:0]=sys.argv[1:]\n'+program,
                *(str(destination/('mcm-modeling-'+k)/'scripts')for k in
                  ('inverse','discrete','mechanisms','statistics','time-series','simulation')),str(verifier/'scripts')],
                cwd=temp,check=True,capture_output=True,text=True)
            if run.stdout.strip()!=expected:
                raise ValueError('Numerical readback failed in installed group '+group)
        alerts = subprocess.run([
            sys.executable, '-B', str(verifier/'scripts/event_alerts.py'),
            str(verifier/'assets/alerts-demo.json')], cwd=temp, check=True,
            capture_output=True, text=True)
        scored = json.loads(alerts.stdout)
        if (scored['validation']['cutoff'] != .7 or scored['test']['hits'] != 0
                or scored['test']['false_alarms'] != 1 or scored['test']['missed'] != 1):
            raise ValueError('Installed event evaluator lost the held-out failure')
        preflight = subprocess.run([
            sys.executable, '-B', str(destination / 'mcm-suite/scripts/audit_bilingual_delivery.py'),
            '--root', str(workspace), '--review', 'verification/bilingual_review.json',
            '--output', 'verification/bilingual_preflight.json',
        ], cwd=temp, capture_output=True, text=True)
        precheck = json.loads(preflight.stdout.strip() or preflight.stderr.strip())
        if preflight.returncode == 0 or precheck.get('status') == 'PRECHECK_PASS':
            raise ValueError('Empty bilingual workspace unexpectedly passed delivery precheck')
        missing_evidence = precheck.get('error') or any(
            row.get('status') == 'FAIL' for row in precheck.get('checks', []))
        if 'Traceback' in preflight.stderr or not missing_evidence:
            raise ValueError('Empty bilingual workspace did not report controlled missing evidence')
    return {'status': 'PASS', 'scope': 'TEMPORARY_FRESH_INSTALL_AND_READBACK',
            'modules': len(EXPECTED_SKILLS), 'precheck': initial['status'],
            'identical_reinstall': 'REUSED', 'installed_cli_checks': 40,
            'specialist_comparison':'PASS',
            'specialist_review_only':'PASS',
            'changed_quantity':'PASS','matured_issue':'PASS',
            'maturity_and_domain_transfer': 'PASS',
            'quantifier_and_veto':'PASS','calibration_and_routing':'PASS','panel_and_cohort':'PASS',
            'reference_center':'PASS',
            'resource_decision_scope':'PASS',
            'offline_ranking':'PASS','full_path_selection':'PASS','three_model_examples':'PASS',
            'previous_targets':'PASS',
            'window_and_change':'PASS',
            'operation_review':'PASS',
            'omitted_unit_guard':'PASS','commuter_calendar':'PASS',
            'independent_reading':'PASS',
            'linked_obligations':'PASS', 'local_kernels':'PASS',
            'independent_method_review':'PASS',
            'bilingual_lookup':'PASS', 'boundary_examples':'PASS',
            'answer_anchors':'PASS', 'changed_paper':'REJECTED',
            'standalone_intake':'PASS','exposure_and_asymmetric_loss':'PASS',
            'task_locator':'PASS','grouped_forecast':'PASS','applied_methods':'PASS','queue_residual':'PASS',
            'review_capacity': 'PASS',
            'panel_and_stability': 'PASS',
            'output_types': len(declared), 'event_alerts': 'PASS',
            'forecast_calendar': 'PASS', 'four_task_screening': 'PASS',
            'bilingual_workspace': 'INITIALIZED', 'empty_delivery': 'REJECTED'}


def main():
    try:
        result = check_fresh_install()
    except (OSError, ValueError, subprocess.CalledProcessError) as error:
        print(json.dumps({'status': 'FAIL', 'error': str(error)}, ensure_ascii=False))
        return 2
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
