"""Integration fixture only. NOT the team's scheduling environment/verifier."""
import json


def reset(seed):
    return {'id': seed, 'activities': ['A'], 'slots': [0, 1], 'forbidden': {'A': [1]}}


def make_prompt(task):
    return ('Schedule every activity in one allowed slot, respecting forbidden slots. '
            'Return only JSON: {"schedule": {"A": 0}}. Task: ' + json.dumps(task))


def verify(task, output):
    # Intentionally fake: checks only JSON syntax. Never use for final counts.
    try:
        json.loads(output)
    except (ValueError, TypeError):
        return {'passed': False, 'reason': 'mock_invalid_json'}
    return {'passed': True, 'reason': 'mock_json_only_not_constraint_checked'}
