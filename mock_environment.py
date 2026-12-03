"""Integration fixture only. NOT the team's scheduling environment/verifier."""


def reset(seed, n=5, slack=2):
    return {'seed': seed, 'n': n, 'slack': slack, 'jobs': [
        {'id': f'J{i}', 'duration': 1, 'deadline': i + 1 + slack, 'after': []}
        for i in range(n)]}


def verify(task, output):
    return False, 'stub'
