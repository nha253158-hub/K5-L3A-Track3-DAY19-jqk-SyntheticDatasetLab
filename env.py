import json
import random
from itertools import permutations


def reset(seed: int, n: int = 5, slack: int = 2) -> dict:
    """Create a deterministic, single-machine scheduling task."""
    if not isinstance(n, int) or isinstance(n, bool) or n < 1:
        raise ValueError("n phải là số nguyên dương")
    if not isinstance(slack, int) or isinstance(slack, bool) or slack < 0:
        raise ValueError("slack phải là số nguyên không âm")
    rng = random.Random(seed)
    ids = []
    for index in range(n):
        value = index + 1
        job_id = ""
        while value:
            value, remainder = divmod(value - 1, 26)
            job_id = chr(65 + remainder) + job_id
        ids.append(job_id)

    order = ids[:]
    rng.shuffle(order)
    durations = {job_id: rng.randint(1, 5) for job_id in ids}

    jobs = []
    end_time = 0
    for position, job_id in enumerate(order):
        after = [
            previous
            for previous in order[:position]
            if rng.random() < 0.25
        ]
        end_time += durations[job_id]
        jobs.append({
            "id": job_id,
            "duration": durations[job_id],
            "deadline": end_time + rng.randint(0, slack),
            "after": after,
        })

    rng.shuffle(jobs)
    return {"seed": seed, "n": n, "slack": slack, "jobs": jobs}


def verify(task: dict, output: str) -> tuple[bool, str]:
    """Check raw model output against the scheduling constraints."""
    try:
        def reject_duplicate_keys(pairs):
            result = {}
            for key, value in pairs:
                if key in result:
                    raise ValueError(f"khóa JSON bị lặp: {key}")
                result[key] = value
            return result

        data = json.loads(output, object_pairs_hook=reject_duplicate_keys)
    except (json.JSONDecodeError, TypeError, ValueError, RecursionError) as exc:
        return False, f"JSON không hợp lệ: {exc}"

    if not isinstance(data, dict) or set(data) != {"schedule"}:
        return False, "JSON phải có đúng một khóa 'schedule'"
    schedule = data["schedule"]
    if not isinstance(schedule, dict):
        return False, "'schedule' phải là object"
    jobs = task.get("jobs") if isinstance(task, dict) else None
    if not isinstance(jobs, list):
        return False, "task không có danh sách jobs hợp lệ"

    ids = [job.get("id") for job in jobs if isinstance(job, dict)]
    if len(ids) != len(jobs) or len(set(ids)) != len(ids):
        return False, "task có id thiếu hoặc trùng"
    if set(schedule) != set(ids):
        return False, "schedule phải có đủ mỗi job đúng một lần, không thừa"
    for job_id, start in schedule.items():
        if not isinstance(start, int) or isinstance(start, bool) or start < 0:
            return False, f"giờ bắt đầu của {job_id} phải là số nguyên không âm"

    for i, job in enumerate(jobs):
        duration = job.get("duration")
        deadline = job.get("deadline")
        if (not isinstance(duration, int) or isinstance(duration, bool)
                or duration <= 0 or not isinstance(deadline, int)
                or isinstance(deadline, bool)):
            return False, f"task có duration/deadline không hợp lệ cho {job['id']}"
        finish = schedule[job["id"]] + duration
        if finish > deadline:
            return False, f"{job['id']} trễ deadline ({finish} > {deadline})"
        after = job.get("after", [])
        if not isinstance(after, list) or any(dep not in ids for dep in after):
            return False, f"danh sách after không hợp lệ cho {job['id']}"
        for dep in after:
            dep_job = next(item for item in jobs if item["id"] == dep)
            if schedule[job["id"]] < schedule[dep] + dep_job["duration"]:
                return False, f"{job['id']} bắt đầu trước khi {dep} hoàn tất"
        for other in jobs[i + 1:]:
            other_id = other["id"]
            if (schedule[job["id"]] < schedule[other_id] + other["duration"]
                    and schedule[other_id] < finish):
                return False, f"{job['id']} và {other_id} bị chồng giờ"

    return True, "lịch hợp lệ"


def reference_solution(task: dict) -> str:
    """Find a valid serial schedule for these small generated tasks."""
    jobs = task["jobs"]
    for order in permutations(jobs):
        schedule = {}
        time = 0
        for job in order:
            if any(dep not in schedule for dep in job["after"]):
                break
            schedule[job["id"]] = time
            time += job["duration"]
            if time > job["deadline"]:
                break
        else:
            return json.dumps({"schedule": schedule})
    raise ValueError("task không có lịch tham chiếu hợp lệ")
