def host_entry(path, digest, base_path, base, data, allocated, policy, launcher, writer_authorization, on_received, requested_role):
    seal, source, _, _ = data
    from .pipeline_contract import require_closed_contract
    from polygon_capsule import BASE, FIRST, load, need
    from aeris_runtime.product_runtime import WorkbenchRuntime

    from aeris_runtime.avd_gate import verify_selected_spec
    require_closed_contract()
    REPO = repository()
    spec = REPO / config()['profileSpec']
    planning = REPO / 'planning/betarc01'
    runtimes = {}
    declared = roles()
    for name in FIRST:
        plan = declared[name]
        runtime = WorkbenchRuntime(path, digest, evidence=REPO / 'evidence/betarc01' / plan['slot'],
                                   planning=planning, spec=spec, seconds=plan['seconds'])
        need(runtime.manifest['candidateCapsule'] == {'sha256': digest, 'baseSHA256': BASE,
                                                    'apkSHA256': seal['apk']}, 'ZIP_RUNTIME_MANIFEST')
        runtimes[name] = runtime
    verify_selected_spec(runtimes[FIRST[0]])


    def preflight(role):
        from aeris_runtime.history_bridge import preflight
        preflight(runtimes[role], role, writer_authorization)

    def consume(permit):
        from aeris_runtime.history_bridge import receive
        runtime = runtimes[permit.role]
        audit = receive(runtime, permit.role, permit, writer_authorization)
        return on_received(runtime, permit, audit)

    return inspect(digest, base_path, base, seal, source, allocated, policy,
                   lambda: load(path, digest, base_path, base) == data,
                   writer_consumer=None if writer_authorization is None else consume,
                   writer_preflight=None if writer_authorization is None else preflight, launcher=launcher, requested_role=requested_role)
