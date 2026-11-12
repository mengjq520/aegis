#!/usr/bin/env python3
"""补全效能平台节点模板与工作流 tplJson 中的 executeSkill / checkSkill。"""
import json
import os
import urllib.request

HOST = "http://127.0.0.1:39281/devops-ai/api/workflow"
CFG = os.path.expanduser("~/.devops/config.json")

# 节点编码 -> (executeSkill, checkSkill, checkType)
BY_CODE = {
    "DES-01": ("application-component-interface", "application-component-interface-checker", "AI"),
    "DES-03": ("requirement-parser", "requirement-reviewer", "AI"),
    "DES-04": ("requirements-review", "test-readiness-checker", "AI"),
    "DEV-02": ("platform-flow-bootstrap", "code-review-assistant", "AI"),
    "TST-05": ("production-release-verifier", "production-release-acceptance-checker", "AI"),
}

ACTIVITY_SUFFIX = {
    "DES-01": "1793160509883",
    "DES-03": "1793160533518",
    "DES-04": "1793161144076",
    "DEV-02": "1793161156254",
    "TST-05": "1793166047979",
}

WF_TPLS = [
    "tpl-1793150680699",
    "tpl-1793169507116",
    "tpl-1793169565941",
    "tpl-1793169622329",
    "tpl-1793169581490",
    "tpl-1793169648450",
    "tpl-1793169597227",
]


def headers():
    key = json.load(open(CFG))["session"]["access_key"]
    return {"access_key": key, "Content-Type": "application/json"}


def get_json(url):
    req = urllib.request.Request(url, headers=headers())
    return json.loads(urllib.request.urlopen(req, timeout=60).read().decode())


def post_json(url, payload):
    body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
    req = urllib.request.Request(url, data=body, headers=headers(), method="POST")
    return json.loads(urllib.request.urlopen(req, timeout=120).read().decode())


def code_from_label(label: str) -> str:
    if not label or "【" not in label:
        return ""
    return label.split("】")[0].replace("【", "").strip()


def patch_activity(activity_code: str, execute_skill: str, check_skill: str, check_type: str):
    detail = get_json(f"{HOST}/activity/detail?activityCode={activity_code}")["data"]
    payload = {k: v for k, v in detail.items() if v is not None and k not in ("createdTime", "updatedTime", "createdBy", "updatedBy")}
    payload["executeSkill"] = execute_skill
    payload["checkSkill"] = check_skill
    payload["checkType"] = check_type
    resp = post_json(f"{HOST}/activity/save", payload)
    if resp.get("code") != 200:
        raise RuntimeError(f"activity save {activity_code}: {resp}")


def patch_tpl(tpl_code: str):
    wf = get_json(f"{HOST}/template/detail?tplCode={tpl_code}")["data"]
    tpl = json.loads(wf["tplJson"])
    changed = 0
    for node in tpl.get("nodes", []):
        if node.get("type") != "activity":
            continue
        data = node.setdefault("data", {})
        label = data.get("label", "")
        code = code_from_label(label)
        if code not in BY_CODE:
            continue
        ex, ck, ck_type = BY_CODE[code]
        exe = data.setdefault("execute", {})
        chk = data.setdefault("check", {})
        if exe.get("skill") != ex or chk.get("skill") != ck or chk.get("type") != ck_type:
            exe["skill"] = ex
            chk["skill"] = ck
            chk["type"] = ck_type
            changed += 1
    if not changed:
        return 0
    wf["tplJson"] = json.dumps(tpl, ensure_ascii=False)
    wf["version"] = wf.get("version", 0)  # server bumps
    save_body = {k: wf[k] for k in wf if k not in ("createdTime", "updatedTime", "createdBy", "updatedBy")}
    resp = post_json(f"{HOST}/template/save", save_body)
    if resp.get("code") != 200:
        raise RuntimeError(f"template save {tpl_code}: {resp}")
    return changed


def main():
    for code, suffix in ACTIVITY_SUFFIX.items():
        ex, ck, ck_type = BY_CODE[code]
        ac = f"ACT-CUSTOM-{suffix}"
        patch_activity(ac, ex, ck, ck_type)
        print("activity", code, ac, "OK")
    for tpl in WF_TPLS:
        n = patch_tpl(tpl)
        print("template", tpl, "patched_nodes", n)


if __name__ == "__main__":
    main()
