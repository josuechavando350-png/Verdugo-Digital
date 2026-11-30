import argparse
import json
import os
from pathlib import Path
import sys
import tempfile
from .adapters import SPECS
from . import local_runtime, product, tenants, closed_loop
from .catalog import catalog, graph
from .common import VerdugoError, encode, identifier
from .engine import Engine
from . import workflow, jobs, reconciliation, readback, surface, recovery, commercial, pilot, backups, office, source_evidence, license_policy, connections, subscriptions, ads, maintenance
from . import cerebro
from .ingress import make_server
from .bridge import contact_bridge
from .diagnostics import doctor
from .mcp import serve


def read_json(value):
    content = Path(value[1:]).read_text() if value.startswith('@') else value
    if len(content.encode()) > 1024*1024: raise VerdugoError('Input exceeds 1 MiB')
    return json.loads(content)


def template(tenant):
    identifier(tenant)
    services = {}
    for item in catalog():
        sid = item['id']
        services[sid] = {'enabled': False, 'license_reviewed': False, 'version': None}
        if sid in local_runtime.SPECS:
            services[sid].update(version=local_runtime.SPECS[sid][2],
                runtime_reviewed=False, timeout_seconds=45)
        if sid in SPECS:
            services[sid].update(base_url='https://example.invalid',
                token_env='VERDUGO_' + tenant.upper() + '_' + sid.upper().replace('-', '_') + '_TOKEN')
    services['chatwoot'].update(account_id=1, inbox_id=1, auth_mode='bearer', result_id_path='payload.contact.id')
    services['medusa'].update(auth_mode='basic')
    services['airbyte'].update(api_surface='cloud_v1')
    services['openmeter'].update(api_surface='oss_v1')
    services['postiz'].update(api_surface='self_hosted')
    services['payload'].update(content_collection='posts', auth_collection='users')
    services['ghost'].update(api_version='v6.0')
    services['saleor'].update(channel='default-channel')
    services['plausible'].update(site_id=None, report_start_date=None, report_end_date=None)
    services['matomo'].update(site_id=None, report_start_date=None, report_end_date=None)
    services['twenty'].update(workspace_id='REPLACE_WORKSPACE_ID', result_id_path='data.createPerson.id')
    services['twenty'].update(readback_reviewed=False, readback_record_path='data.person')
    services['chatwoot'].update(readback_reviewed=False, readback_record_path='payload')
    services['langfuse']['username'] = 'REPLACE_LANGFUSE_PUBLIC_KEY'
    services['posthog']['project_id'] = 1
    services['listmonk']['username'] = 'verdugo-api'
    services['activepieces']['project_id'] = 'REPLACE_PROJECT_ID'
    services['prometheus']['allowed_queries'] = ['up']
    from .service_reads import FIXED_ORIGINS
    for sid, origin in FIXED_ORIGINS.items():
        services[sid]['base_url'] = origin
    services['android-sms-gateway'].update(username=None)
    services['lighthouse-ci'].update(username=None)
    services['clickhouse'].update(username=None)
    services['dittofeed'].update(workspace_id=None)
    from .tanda1_reads import PROXY_ONLY
    for sid in PROXY_ONLY:
        services[sid].update(auth_mode='reviewed_proxy_bearer', proxy_auth_reviewed=False)
    services['fides'].update(auth_mode='native_oauth_bearer')
    services['uptime-kuma'].update(auth_mode='native_api_key_bearer', api_access_reviewed=False)
    services['gotenberg'].update(auth_mode='reviewed_proxy_bearer', proxy_auth_reviewed=False)
    from .operations_reads import PROXY_ONLY as OPERATIONS_PROXY_ONLY
    for sid in OPERATIONS_PROXY_ONLY:
        services[sid].update(auth_mode='reviewed_proxy_bearer', proxy_auth_reviewed=False)
    services['apache-answer'].update(auth_mode='native_user_bearer')
    from .platform_reads import AUTH_MODES, PROXY_ONLY as PLATFORM_PROXIES
    for sid, mode in AUTH_MODES.items():
        services[sid]['auth_mode'] = mode
        if sid in PLATFORM_PROXIES: services[sid]['proxy_auth_reviewed'] = False
    services['killbill']['proxy_tenant_binding_reviewed'] = False
    for sid in ('datahub', 'bifrost'): services[sid]['native_auth_enforced_reviewed'] = False
    services['magentic-ui'].update(user_id=None, user_scope_reviewed=False)
    services['taguette'].update(project_id=None, document_id=None)
    from .completion_reads import AUTH_MODES as COMPLETION_AUTH, PROXY_ONLY as COMPLETION_PROXIES
    for sid, mode in COMPLETION_AUTH.items():
        services[sid]['auth_mode'] = mode
        if sid in COMPLETION_PROXIES:
            services[sid]['proxy_auth_reviewed'] = False
    services['anubis'].update(username=None, native_auth_enforced_reviewed=False)
    services['meta-ads'].update(base_url='https://graph.facebook.com', api_version='v26.0', account_id=None,
                                account_scope_reviewed=False, report_start_date=None, report_end_date=None)
    services['google-ads'].update(base_url='https://googleads.googleapis.com',
                                developer_token_env=None, oauth_scope_reviewed=False)
    services['debezium'].update(connector_id=None, debezium_connector_reviewed=False)
    services['otel-collector'].update(default_metrics_names_reviewed=False)
    for sid in ('huginn', 'opengmb', 'livekit', 'webmention-io', 'datosmex'):
        services[sid].update(account_scope_reviewed=False)
    services['livekit'].update(api_key_env=None)
    services['webmention-io'].update(base_url='https://webmention.io')
    services['datosmex'].update(base_url='https://www.banxico.org.mx')
    from .public_reads import ORIGINS as PUBLIC_ORIGINS
    for sid, origin in PUBLIC_ORIGINS.items():
        services[sid].update(base_url=origin, token_env=None, auth_mode='public_no_credentials', public_access_reviewed=False)
    services['gdeltdoc'].update(query_terms=None)
    services['wbgapi'].update(country=None, year=2024)
    services['mcp-gsc'].update(base_url='https://www.googleapis.com', oauth_scope_reviewed=False)
    services['praw'].update(base_url='https://oauth.reddit.com', oauth_scope_reviewed=False,
                            free_api_access_reviewed=False, subreddit=None)
    services['python-podcastindex'].update(base_url='https://api.podcastindex.org',
                                          api_key_env=None, account_scope_reviewed=False)
    services['letta'].update(api_surface='letta_code_app_server')
    services['humanlayer'].update(api_surface='riptide_api')
    services['openhands'].update(api_surface='openhands_agent_server_1_62')
    services['krayin-crm'].update(session_cookie_name=None, account_scope_reviewed=False, admin_path='admin')
    return {'tenants': {tenant: {'services': services, 'ingress': {}}}}


def main(argv=None):
    parser = argparse.ArgumentParser(prog='verdugo', description='Verdugo Digital unified control plane')
    parser.add_argument('--config')
    parser.add_argument('--state', default='.state/verdugo.sqlite3')
    parser.add_argument('--tenant', default='nexus')
    parser.add_argument('--actor', default='local-operator')
    parser.add_argument('--role', choices=['operator', 'viewer', 'approver'], default='operator')
    sub = parser.add_subparsers(dest='cmd', required=True)
    for name in ('status', 'catalog', 'graph', 'mcp', 'demo', 'sources', 'runtime-check'): sub.add_parser(name)
    p = sub.add_parser('licenses'); p.add_argument('project_id', nargs='?')
    p = sub.add_parser('connections'); p.add_argument('project_id', nargs='?')
    p = sub.add_parser('product-status'); p.add_argument('--dataset', choices=['real', 'demo'], default='real')
    p = sub.add_parser('init'); p.add_argument('--out', default='verdugo.local.json')
    p = sub.add_parser('source-inspect'); p.add_argument('project_id')
    p = sub.add_parser('events'); p.add_argument('--after', type=int, default=0)
    for name in ('plan', 'run', 'workflow', 'bridge', 'readback', 'surface', 'product-run'):
        p = sub.add_parser(name); p.add_argument('input', help='JSON text or @path.json')
        if name != 'plan': p.add_argument('--execute', action='store_true')
    p = sub.add_parser('doctor'); p.add_argument('--probe-id', default='configuration-check')
    p.add_argument('--execute', action='store_true')
    p = sub.add_parser('approve'); p.add_argument('key'); p.add_argument('fingerprint')
    p.add_argument('--ttl', type=int, default=600)
    p = sub.add_parser('approve-batch'); p.add_argument('input'); p.add_argument('--ttl', type=int, default=600)
    p = sub.add_parser('queue'); p.add_argument('--limit', type=int, default=50)
    p = sub.add_parser('job'); p.add_argument('job_id')
    p = sub.add_parser('job-plan'); p.add_argument('job_id')
    p = sub.add_parser('worker'); p.add_argument('--execute', action='store_true')
    p = sub.add_parser('job-resume'); p.add_argument('job_id'); p.add_argument('--execute', action='store_true')
    sub.add_parser('reconciliation-list')
    p = sub.add_parser('reconcile'); p.add_argument('input'); p.add_argument('--execute', action='store_true')
    p = sub.add_parser('reconcile-readback'); p.add_argument('input'); p.add_argument('--execute', action='store_true')
    p = sub.add_parser('recover-running'); p.add_argument('input'); p.add_argument('--execute', action='store_true')
    for name in ('commercial-record', 'commercial-report', 'commercial-next'):
        p = sub.add_parser(name)
        p.add_argument('input', nargs='?', help='JSON or @file; report and next have safe defaults')
        if name == 'commercial-record': p.add_argument('--execute', action='store_true')
    p = sub.add_parser('sales-win'); p.add_argument('input'); p.add_argument('--execute',action='store_true')
    p = sub.add_parser('sales-intake'); p.add_argument('input'); p.add_argument('--execute', action='store_true')
    p = sub.add_parser('ads-import'); p.add_argument('input'); p.add_argument('--platform', choices=['google','meta'], required=True)
    p.add_argument('--execute', action='store_true'); p.add_argument('--dataset', choices=['real','demo'], default='real'); p.add_argument('--currency', default='MXN')
    p = sub.add_parser('ads-report')
    for flag in ('start-date','end-date','compare-start','compare-end','month','currency','dataset','platform'): p.add_argument('--'+flag)
    p.add_argument('--budget-month', type=float)
    p = sub.add_parser('sales-desk'); p.add_argument('input', nargs='?')
    p = sub.add_parser('pilot'); p.add_argument('input'); p.add_argument('--execute', action='store_true')
    for name in ('closed-loop-plan','closed-loop-run','closed-loop-export','closed-loop-match','closed-loop-report','closed-loop-reconcile'):
        p = sub.add_parser(name)
        p.add_argument('--tenant', default=argparse.SUPPRESS)
        if name in ('closed-loop-plan','closed-loop-run'): p.add_argument('--key', required=name=='closed-loop-run')
        if name in ('closed-loop-run','closed-loop-match','closed-loop-reconcile'): p.add_argument('--execute',action='store_true')
        if name=='closed-loop-match': p.add_argument('--day',required=True)
        if name=='closed-loop-export': p.add_argument('--to',required=True)
        if name=='closed-loop-report':
            p.add_argument('--start-date');p.add_argument('--end-date')
        if name=='closed-loop-reconcile':
            p.add_argument('--event-id',required=True);p.add_argument('--outcome',choices=['uploaded','not_uploaded'],required=True);p.add_argument('--evidence',required=True)
    p = sub.add_parser('backup-local'); p.add_argument('--to', required=True)
    p = sub.add_parser('verify-backup'); p.add_argument('--file', required=True)
    p = sub.add_parser('backup-product'); p.add_argument('--to')
    p = sub.add_parser('verify-product-backup'); p.add_argument('--directory', required=True)
    p = sub.add_parser('restore-product'); p.add_argument('--from', dest='source', required=True)
    p.add_argument('--to', required=True); p.add_argument('--execute', action='store_true')
    sub.add_parser('installation-check')
    p = sub.add_parser('panel'); p.add_argument('--port', type=int, default=8766)
    p = sub.add_parser('ingress-local'); p.add_argument('--port', type=int, default=8765)
    p = sub.add_parser('tenant-add', help='Add a client tenant to --config with every service off')
    p.add_argument('name'); p.add_argument('--execute', action='store_true')
    p = sub.add_parser('client-register', help='Create the payment switch for --tenant (starts off)')
    p.add_argument('--label', required=True); p.add_argument('--grace-days', type=int, default=0)
    p.add_argument('--execute', action='store_true')
    p = sub.add_parser('client-pay', help='Declare a payment for --tenant: --until YYYY-MM-DD or --months N')
    g = p.add_mutually_exclusive_group(required=True)
    g.add_argument('--until'); g.add_argument('--months', type=int)
    p.add_argument('--execute', action='store_true')
    p = sub.add_parser('client-pause'); p.add_argument('--reason', required=True)
    p.add_argument('--execute', action='store_true')
    p = sub.add_parser('client-resume'); p.add_argument('--execute', action='store_true')
    sub.add_parser('client-status'); sub.add_parser('client-list')
    p = sub.add_parser('cerebro', help='Cerebro: fichas, revisión, juez, escritor, pronóstico, plan, aprendizaje y memoria por cliente; sin red')
    p.add_argument('accion', choices=cerebro.ACCIONES); p.add_argument('input', nargs='?', help='Texto de búsqueda, id de ficha, JSON o @ruta.json')
    p.add_argument('--tema'); p.add_argument('--out'); p.add_argument('--execute', action='store_true')
    args = parser.parse_args(argv)
    engine = None
    try:
        if args.cmd == 'init':
            fd = os.open(Path(args.out).expanduser(), os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600)
            with os.fdopen(fd, 'w') as f: f.write(json.dumps(template(args.tenant), indent=2)+'\n')
            print(encode({'created': args.out, 'registered': len(catalog()), 'enabled': 0})); return 0
        if args.cmd == 'catalog': print(encode(catalog())); return 0
        if args.cmd == 'sources': print(encode(source_evidence.report())); return 0
        if args.cmd == 'licenses': print(encode(license_policy.summary(args.project_id))); return 0
        if args.cmd == 'connections': print(encode(connections.summary(args.project_id))); return 0
        if args.cmd == 'runtime-check':
            availability = local_runtime.inventory()
            print(encode(availability))
            return 0 if availability['state'] == 'available' else 1
        if args.cmd == 'source-inspect': print(encode(source_evidence.report(args.project_id))); return 0
        if args.cmd == 'graph': print(encode(graph(SPECS))); return 0
        if args.cmd == 'cerebro' and args.accion not in cerebro.CON_ESTADO:
            print(encode(cerebro.cli(args.accion, args.input, args.tema, args.out, read_json))); return 0
        if args.cmd == 'verify-backup': print(encode(backups.verify(args.file))); return 0
        if args.cmd == 'verify-product-backup':
            print(encode(maintenance.verify_set(args.directory))); return 0
        if args.cmd == 'restore-product':
            print(encode(maintenance.restore_set(args.source, args.to, args.role, args.execute))); return 0
        if args.cmd == 'demo':
            with tempfile.TemporaryDirectory(prefix='verdugo-demo-') as directory:
                engine = Engine(Path(directory)/'demo.sqlite3')
                spec = json.loads((Path(__file__).parent.parent/'examples'/'demo.json').read_text())
                result = workflow.run(engine, spec, execute=True)
                print(encode({'synthetic_only': True, 'external_calls': 0, 'workflow': result}))
                return 0 if result['state'] == 'succeeded' else 1
        if args.cmd == 'tenant-add':
            if not args.config: raise VerdugoError('tenant-add requires --config')
            print(encode(tenants.add(args.config, args.name, args.role, args.execute))); return 0
        if args.cmd == 'panel':
            try:
                from .panel_server import run as panel_run
            except ImportError:
                raise VerdugoError('Instala las dependencias del panel: python -m pip install -r panel/requirements.txt') from None
            panel_run(args.config, args.state, args.role, args.port)
            return 0
        if args.cmd in ('backup-product', 'installation-check') and not args.config:
            raise VerdugoError('Se requiere --config para comprobar o respaldar el producto')
        config = json.loads(Path(args.config).expanduser().read_text()) if args.config else None
        engine = Engine(str(Path(args.state).expanduser()) if args.state != ':memory:' else args.state, config, args.tenant, args.actor, args.role)
        if args.cmd == 'ingress-local':
            if args.state == ':memory:' or args.role != 'operator':
                raise VerdugoError('Local ingress requires persistent state and operator role')
            engine.close(); engine = None
            factory = lambda: Engine(str(Path(args.state).expanduser()) if args.state != ':memory:' else args.state, config, args.tenant, args.actor, args.role)
            with make_server(factory, args.port) as server:
                print(encode({'local_acceptance_only': True, 'bind': server.server_address,
                              'public_deployment': False}), flush=True)
                server.serve_forever()
            return 0
        if args.cmd == 'mcp': serve(engine); return 0
        if args.cmd == 'status': result = engine.status()
        elif args.cmd == 'product-status': result = product.overview(engine, args.dataset)
        elif args.cmd == 'product-run': result = product.observe(engine, read_json(args.input), args.execute)
        elif args.cmd == 'events': result = engine.events(args.after)
        elif args.cmd == 'ads-import': result = ads.import_file(engine, args.input, args.platform, args.execute, args.dataset, args.currency)
        elif args.cmd == 'cerebro': result = cerebro.con_estado(engine, args.accion, args.input, args.execute, args.out, read_json)
        elif args.cmd == 'ads-report': result = ads.report(engine, {k:getattr(args,k) for k in ('start_date','end_date','compare_start','compare_end','month','currency','dataset','platform','budget_month') if getattr(args,k) is not None})
        elif args.cmd == 'client-register': result = subscriptions.register(engine, args.label, args.grace_days, args.execute)
        elif args.cmd == 'client-pay': result = subscriptions.pay(engine, args.until, args.months, args.execute)
        elif args.cmd == 'client-pause': result = subscriptions.pause(engine, args.reason, args.execute)
        elif args.cmd == 'client-resume': result = subscriptions.resume(engine, args.execute)
        elif args.cmd == 'client-status': result = subscriptions.state(engine)
        elif args.cmd == 'client-list': result = subscriptions.listing(engine)
        elif args.cmd == 'queue': result = jobs.overview(engine, args.limit)
        elif args.cmd == 'job': result = jobs.get(engine, args.job_id)
        elif args.cmd == 'job-plan': result = jobs.plan(engine, args.job_id)['plan']
        elif args.cmd == 'worker': result = jobs.work(engine, args.execute)
        elif args.cmd == 'job-resume':
            result = jobs.resume(engine, args.job_id) if args.execute else {'state': 'planned', 'job': jobs.get(engine, args.job_id)}
        elif args.cmd == 'reconciliation-list': result = reconciliation.pending(engine)
        elif args.cmd == 'recover-running': result = recovery.recover_running(engine, read_json(args.input), args.execute)
        elif args.cmd == 'sales-win': result = office.win(engine, read_json(args.input), args.execute)
        elif args.cmd == 'sales-intake': result = office.intake(engine, read_json(args.input), args.execute)
        elif args.cmd == 'sales-desk': result = office.desk(engine, read_json(args.input) if args.input else None)
        elif args.cmd == 'pilot': result = pilot.check(engine, read_json(args.input), args.execute)
        elif args.cmd == 'closed-loop-plan': result = closed_loop.plan(engine,args.key)
        elif args.cmd == 'closed-loop-run': result = closed_loop.run(engine,args.key,args.execute)
        elif args.cmd == 'closed-loop-match': result = closed_loop.match(engine,args.day,args.execute)
        elif args.cmd == 'closed-loop-export': result = closed_loop.export(engine,args.to)
        elif args.cmd == 'closed-loop-report': result = closed_loop.report(engine,args.start_date,args.end_date)
        elif args.cmd == 'closed-loop-reconcile': result = closed_loop.reconcile(engine,args.event_id,args.outcome,args.evidence,args.execute)
        elif args.cmd == 'backup-local': result = backups.create(engine, args.to)
        elif args.cmd == 'backup-product': result = maintenance.create_set(engine, args.config, args.to)
        elif args.cmd == 'installation-check':
            result = maintenance.readiness(engine, args.config, Path(__file__).resolve().parents[1]/'panel/dist')
            print(encode(result)); return 0 if result['state'] == 'local_checks_passed' else 1
        elif args.cmd == 'commercial-record':
            if args.input is None: raise VerdugoError('commercial-record requires an event')
            result = commercial.record(engine, read_json(args.input), args.execute)
        elif args.cmd == 'commercial-report': result = commercial.report(engine, read_json(args.input) if args.input else None)
        elif args.cmd == 'commercial-next': result = commercial.next_actions(engine, read_json(args.input) if args.input else None)
        elif args.cmd == 'readback': result = readback.verify(engine, read_json(args.input), args.execute)
        elif args.cmd == 'surface': result = surface.overview(engine, read_json(args.input), args.execute)
        elif args.cmd == 'reconcile-readback':
            result = readback.confirm(engine, read_json(args.input)) if args.execute else {'state': 'planned', 'note': 'Separate approver required; no evidence applied'}
        elif args.cmd == 'reconcile':
            result = reconciliation.confirm(engine, read_json(args.input)) if args.execute else {
                'state': 'planned', 'note': 'Human evidence not applied; --execute and approver role required'}
        elif args.cmd == 'approve': result = engine.approve(args.key, args.fingerprint, args.ttl)
        elif args.cmd == 'approve-batch':
            batch = read_json(args.input)
            if isinstance(batch, dict): batch = batch['approval_batch']
            result = engine.approve_many(batch, args.ttl)
        elif args.cmd == 'bridge': result = contact_bridge(engine, read_json(args.input), args.execute)
        elif args.cmd == 'doctor': result = doctor(engine, args.probe_id, args.execute)
        elif args.cmd == 'plan': result = engine.plan(read_json(args.input))
        elif args.cmd == 'run': result = engine.execute(read_json(args.input), args.execute)
        else: result = workflow.run(engine, read_json(args.input), args.execute)
        print(encode(result))
        return 1 if isinstance(result, dict) and result.get('state') in ('failed', 'uncertain', 'paused', 'awaiting_approval', 'incomplete', 'not_configured', 'blocked', 'dead', 'pending', 'unverified', 'mismatch', 'running') else 0
    except (VerdugoError, ValueError, OSError, TypeError) as exc:
        print(encode({'error': str(exc)}), file=sys.stderr)
        return 2
    finally:
        if engine is not None: engine.close()


if __name__ == '__main__':
    raise SystemExit(main())
