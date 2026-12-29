"""Scope tests separate a method's topic from a prediction's evidence."""

from pathlib import Path
import sys
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
from target_mode import target_mode, PROMPTS
from evidence_review import review_evidence
from intake import standalone


@pytest.mark.parametrize(
    'prompt,topics,expected',
    [
        ('Find the load with the greatest static deflection.', {'equilibrium-geometry'}, 'none'),
        ('Only compare past forecasts with their verified readings.', {'forecast'}, 'retrospective'),
        ('Replay the recorded period and then forecast next week.', {'forecast'}, 'time_series'),
        ('槽中初始有清水，盐水流入。多久达到给定浓度？', {'balance'}, 'mechanism'),
        ('Predict the outcome for each unseen machine.', {'classification'}, 'new_case'),
        ('在两个情景下比较总损失。', {'risk'}, 'conditional'),
        ('Use each daily series to forecast next month.', set(), 'time_series'),
        ('按过去的记录重放，不外推。', set(), 'retrospective'),
        ('根据明年已公布的日历算营业天数。', set(), 'none'),
    ],
)
def test_scope(prompt, topics, expected):
    got, basis = target_mode(prompt, 'CANDIDATES', 'NOT_REQUESTED', topics)
    assert got == expected and basis['check'] == PROMPTS[got]


def test_decision_and_evidence_precedence():
    sample = 'Based on weekly series, forecast the amount tomorrow.'
    for role in ('COMMUNICATION', 'REUSE'):
        assert target_mode(sample, role, 'NOT_REQUESTED', {'forecast'})[0] == 'none'
    for status, expected in [('INSUFFICIENT', 'unsupported'), ('BRANCHES', 'conditional')]:
        assert target_mode(sample, 'CANDIDATES', status, {'forecast'})[0] == expected


def test_conflicting_dated_claims():
    data = dict(
        kind='forecast',
        target='output',
        issue='before the shift',
        basis='hourly progression',
        support='branches',
        branches=[dict(name=x, basis='calibrated') for x in ('hot', 'cold')],
    )
    result = review_evidence(
        dict(request='Forecast the next reading.', forecast_evidence=data),
        {'work': 'analysis'},
        {'paired-trend'},
        {'uniform_steps': False},
        'NOT_REQUESTED',
    )
    assert result['status'] == 'INSUFFICIENT'


def test_examples_modes():
    import json

    example = json.loads((Path(__file__).resolve().parents[1] / 'assets/intake-example.json').read_bytes())
    items = standalone(example)['tasks']
    assert [i['forecast_mode'] for i in items] == ['conditional', 'none']
