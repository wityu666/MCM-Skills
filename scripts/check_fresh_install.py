#!/usr/bin/env python3
"""Install, verify bytes/reuse, and exercise a fresh bilingual workspace."""
import json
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
        verifier = destination/'mcm-result-verifier'
        selection = subprocess.run([
            sys.executable, '-I', '-B', '-c',
            "import sys;sys.path.insert(0,sys.argv[1]);from decision_checks import review_bounds;"
            "print(review_bounds([2,1,1],[0,1,None],2)['expected_yield_bounds'])",
            str(verifier/'scripts')], cwd=temp, check=True, capture_output=True, text=True)
        if selection.stdout.strip()!='[0.5, 1.0]':
            raise ValueError('Installed review checker failed an unresolved tie')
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
            'identical_reinstall': 'REUSED', 'installed_cli_checks': 9,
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
