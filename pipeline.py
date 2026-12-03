"""Lab 19: model runs, JSONL, verifier attacks, and reproducible counts (stdlib only)."""
import argparse
import collections
import importlib
import json
import time
import urllib.request
from pathlib import Path


def write_rows(path, rows):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open('w', encoding='utf-8') as f:
        for row in rows:
            f.write(json.dumps(row, ensure_ascii=False) + '\n')


def read_rows(path):
    with open(path, encoding='utf-8') as f:
        return [json.loads(line) for line in f if line.strip()]


def check(adapter, task, output):
    result = adapter.verify(task, output)
    if isinstance(result, tuple) and len(result) == 2:
        result = dict(passed=result[0], reason=result[1])
    if not isinstance(result, dict) or type(result.get('passed')) is not bool:
        raise ValueError('verify must return {passed: bool, reason: str}')
    if not isinstance(result.get('reason'), str):
        raise ValueError('verify reason must be a string')
    return result


def make_prompt(task):
    return (
        'Schedule jobs on ONE machine, available from time 0. Each job must appear '
        'exactly once. Start times must be nonnegative JSON integers (not booleans). '
        'Jobs cannot overlap. Each job must start at or after the finish of every '
        'job in its after list, and finish at or before its deadline. '
        'Return ONLY a JSON object with exactly this structure: '
        '{"schedule": {"job_id": start_time, ...}}. No markdown or explanation. '
        'Task: ' + json.dumps(task, ensure_ascii=False)
    )


def generate(args):
    adapter = importlib.import_module(args.adapter)
    if args.backend != 'mock' and args.adapter == 'mock_environment':
        raise ValueError('Use a real adapter for real model generation')
    destination = Path(args.output)
    destination.parent.mkdir(parents=True, exist_ok=True)
    # Exclusive creation prevents accidentally overwriting an earlier experiment.
    with destination.open('x', encoding='utf-8') as f:
        for seed in range(args.start_seed, args.start_seed + args.tasks):
            task = adapter.reset(seed, n=args.n, slack=args.slack)
            prompt = make_prompt(task)
            for run in range(args.runs):
                model_seed = seed * args.runs + run
                row = dict(seed=seed, n=args.n, slack=args.slack, run=run, model_seed=model_seed, task=task,
                           prompt=prompt, output='', passed=False, reason='',
                           backend=args.backend, model=args.model, adapter=args.adapter,
                           temperature=args.temperature, status='ok')
                started = time.monotonic()
                try:
                    if args.backend == 'mock':
                        row['output'] = json.dumps({'schedule': {job['id']: 0 for job in task['jobs']}})
                    else:
                        payload = dict(model=args.model, prompt=prompt, stream=False,
                                       options=dict(seed=model_seed, temperature=args.temperature,
                                                    num_predict=args.max_tokens))
                        request = urllib.request.Request(args.url.rstrip('/') + '/api/generate',
                            data=json.dumps(payload).encode(), headers={'Content-Type': 'application/json'})
                        with urllib.request.urlopen(request, timeout=args.timeout) as response:
                            result = json.load(response)
                        if result.get('done_reason') == 'length':
                            row['truncated'] = True
                        row['output'] = result['response']
                except Exception as exc:
                    row.update(status='model_error', reason=f'{type(exc).__name__}: {exc}')
                if row['status'] == 'ok':
                    try:
                        row.update(check(adapter, task, row['output']))
                    except Exception as exc:
                        row.update(status='verifier_error', reason=f'{type(exc).__name__}: {exc}')
                row['elapsed_seconds'] = round(time.monotonic() - started, 3)
                f.write(json.dumps(row, ensure_ascii=False) + '\n')
                f.flush()
                print(f"seed={seed} run={run} status={row['status']} passed={row['passed']}")


def summarize(args):
    rows = read_rows(args.input)
    real = [r for r in rows if r['backend'] != 'mock' and r['adapter'] != 'mock_environment']
    verified = [r for r in real if r['status'] == 'ok']
    accepted = [r for r in verified if r['passed']]
    rejected = [r for r in verified if not r['passed']]
    groups = collections.defaultdict(set)
    for r in verified:
        groups[(r['seed'], r.get('n'), r.get('slack'))].add(r['passed'])
    report = dict(total_rows=len(rows), mock_rows=len(rows)-len(real), real_attempts=len(real),
                  verified_runs=len(verified), passed=len(accepted), failed=len(rejected),
                  errors=len(real)-len(verified),
                  pass_rate=len(accepted)/len(verified) if verified else None,
                  tasks_with_pass_and_fail=sum(len(v) == 2 for v in groups.values()),
                  rejection_reasons=dict(collections.Counter(r['reason'] for r in rejected)))
    out = Path(args.directory)
    write_rows(out / 'accepted.jsonl', accepted)
    write_rows(out / 'rejected.jsonl', rejected)
    write_rows(out / 'errors.jsonl', [r for r in real if r['status'] != 'ok'])
    (out / 'summary.json').write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding='utf-8')
    print(json.dumps(report, ensure_ascii=False, indent=2))


def attacks(args):
    adapter = importlib.import_module(args.adapter)
    cases = read_rows(args.cases)
    results = []
    for case in cases:
        result = dict(case)
        try:
            result.update(check(adapter, case['task'], case['output']))
            result['status'] = 'ok'
            result['matches_expected'] = result['passed'] == case['expected_passed']
        except Exception as exc:
            result.update(status='verifier_error', passed=None, reason=f'{type(exc).__name__}: {exc}',
                          matches_expected=False)
        results.append(result)
    write_rows(args.output, results)
    print(json.dumps(dict(cases=len(results), matched=sum(r['matches_expected'] for r in results),
                         unexpected_accepts=sum(r['passed'] is True and not r['expected_passed'] for r in results),
                         errors=sum(r['status'] != 'ok' for r in results))))


def reverify(args):
    adapter = importlib.import_module(args.adapter)
    if args.adapter == 'mock_environment':
        raise ValueError('Reverification requires a real adapter')
    rows = read_rows(args.input)
    for row in rows:
        if row['backend'] == 'mock' or row['status'] == 'model_error':
            continue
        row['previous_verification'] = {k: row.get(k) for k in ('passed', 'reason', 'adapter', 'status')}
        row['adapter'] = args.adapter
        try:
            row.update(check(adapter, row['task'], row['output']))
            row['status'] = 'ok'
        except Exception as exc:
            row.update(passed=False, status='verifier_error', reason=f'{type(exc).__name__}: {exc}')
    if Path(args.output).exists():
        raise FileExistsError(args.output)
    if Path(args.input).resolve() == Path(args.output).resolve():
        raise ValueError('Use a separate output file')
    write_rows(args.output, rows)


def main():
    parser = argparse.ArgumentParser()
    sub = parser.add_subparsers(dest='command', required=True)
    gen = sub.add_parser('generate')
    gen.add_argument('--adapter', default='mock_environment')
    gen.add_argument('--backend', choices=['mock', 'ollama'], default='mock')
    gen.add_argument('--model', default='qwen2.5:3b')
    gen.add_argument('--url', default='http://localhost:11434')
    gen.add_argument('--tasks', type=int, default=10)
    gen.add_argument('--runs', type=int, default=3)
    gen.add_argument('--n', type=int, default=5)
    gen.add_argument('--slack', type=int, default=2)
    gen.add_argument('--start-seed', type=int, default=0)
    gen.add_argument('--temperature', type=float, default=0.7)
    gen.add_argument('--max-tokens', type=int, default=2048)
    gen.add_argument('--timeout', type=float, default=180)
    gen.add_argument('--output', required=True)
    gen.set_defaults(func=generate)
    stats = sub.add_parser('summarize')
    stats.add_argument('--input', required=True)
    stats.add_argument('--directory', required=True)
    stats.set_defaults(func=summarize)
    attack = sub.add_parser('attack')
    attack.add_argument('--adapter', required=True)
    attack.add_argument('--cases', required=True)
    attack.add_argument('--output', required=True)
    attack.set_defaults(func=attacks)
    redo = sub.add_parser('reverify')
    redo.add_argument('--adapter', required=True)
    redo.add_argument('--input', required=True)
    redo.add_argument('--output', required=True)
    redo.set_defaults(func=reverify)
    args = parser.parse_args()
    if args.command == 'generate' and (args.tasks < 1 or args.runs < 1 or args.n < 1 or args.slack < 0):
        parser.error('tasks, runs, n must be positive; slack must be nonnegative')
    args.func(args)


if __name__ == '__main__':
    main()
