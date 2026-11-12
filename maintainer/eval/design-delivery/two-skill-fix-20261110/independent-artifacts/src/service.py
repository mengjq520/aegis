def get_report(tenant, report_id, store):
    check_permission(tenant, report_id)
    report = store.find(tenant, report_id)
    if report is None:
        return {"status": 404}
    return {"status": 200, "data": report}
