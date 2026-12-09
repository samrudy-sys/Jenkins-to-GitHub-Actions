#!/usr/bin/env python3
"""Generate a self-contained interactive HTML executive & technical proof report (reports/index.html)."""

from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
INVENTORY_PATH = ROOT / "migration" / "scope" / "inventory.json"
PROOF_PATH = ROOT / "migration" / "evidence" / "artifactory_proof.json"
REPORT_PATH = ROOT / "reports" / "index.html"


def build_report() -> Path:
    inv = json.loads(INVENTORY_PATH.read_text(encoding="utf-8"))
    proof = json.loads(PROOF_PATH.read_text(encoding="utf-8"))

    s = inv["summary"]
    leg = proof["legacy_jenkins_rollback"]
    cold = proof["target_gha_cold_run"]
    warm = proof["target_gha_warm_cache"]
    imp = proof["improvement"]

    # Scale-out projection for ~30,000 Jenkins jobs based on observed slice ratios
    est_total = inv["estate_context"]["total_org_jenkins_jobs_estimate"]
    retired_est = int(round(est_total * (s["retired_items"] / s["total_legacy_items"])))
    consolidated_est = int(round(est_total * (s["consolidated_items"] / s["total_legacy_items"])))
    active_est = est_total - retired_est

    embedded_data = json.dumps({"inventory": inv, "proof": proof}, indent=None)

    html = f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>Aviva Jenkins + ADO → GitHub Actions Migration Proof</title>
  <style>
    :root {{
      --bg: #0b1220;
      --surface: #121c2e;
      --surface-2: #19263d;
      --border: #253654;
      --text: #e6edf7;
      --muted: #93a4be;
      --accent: #38bdf8;
      --green: #22c55e;
      --amber: #f59e0b;
      --red: #ef4444;
      --purple: #a78bfa;
    }}
    * {{ box-sizing: border-box; }}
    body {{
      margin: 0;
      font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Inter, sans-serif;
      background: var(--bg);
      color: var(--text);
      line-height: 1.5;
    }}
    .container {{ max-width: 1220px; margin: 0 auto; padding: 32px 24px 64px; }}
    header {{
      display: flex; justify-content: space-between; align-items: flex-start; gap: 16px;
      border-bottom: 1px solid var(--border); padding-bottom: 20px; margin-bottom: 28px;
    }}
    h1 {{ margin: 0 0 6px; font-size: 26px; letter-spacing: -0.02em; }}
    .subtitle {{ color: var(--muted); font-size: 14px; margin: 0; }}
    .badge {{
      display: inline-block; padding: 4px 10px; border-radius: 999px;
      font-size: 12px; font-weight: 600; letter-spacing: 0.02em;
      background: rgba(56, 189, 248, 0.14); color: var(--accent); border: 1px solid rgba(56, 189, 248, 0.3);
    }}
    .kpi-grid {{
      display: grid; grid-template-columns: repeat(auto-fit, minmax(190px, 1fr));
      gap: 14px; margin-bottom: 28px;
    }}
    .kpi {{
      background: var(--surface); border: 1px solid var(--border); border-radius: 10px;
      padding: 16px 18px;
    }}
    .kpi-label {{ font-size: 12px; color: var(--muted); text-transform: uppercase; letter-spacing: 0.04em; }}
    .kpi-val {{ font-size: 28px; font-weight: 700; margin: 4px 0 2px; }}
    .kpi-sub {{ font-size: 12px; color: var(--muted); }}
    .section {{
      background: var(--surface); border: 1px solid var(--border); border-radius: 12px;
      padding: 22px 24px; margin-bottom: 24px;
    }}
    .section h2 {{ margin: 0 0 6px; font-size: 18px; }}
    .section-desc {{ color: var(--muted); font-size: 13px; margin: 0 0 18px; }}
    .tabs {{ display: flex; gap: 8px; flex-wrap: wrap; margin-bottom: 16px; }}
    .tab-btn {{
      background: var(--surface-2); color: var(--text); border: 1px solid var(--border);
      padding: 7px 14px; border-radius: 8px; cursor: pointer; font-size: 13px; font-weight: 500;
    }}
    .tab-btn.active {{ background: var(--accent); color: #06101f; border-color: var(--accent); font-weight: 600; }}
    table {{ width: 100%; border-collapse: collapse; font-size: 13px; }}
    th, td {{ text-align: left; padding: 10px 12px; border-bottom: 1px solid var(--border); vertical-align: top; }}
    th {{ color: var(--muted); font-weight: 600; font-size: 12px; text-transform: uppercase; letter-spacing: 0.03em; }}
    tr.clickable:hover {{ background: rgba(56, 189, 248, 0.06); cursor: pointer; }}
    .pill {{
      display: inline-block; padding: 2px 8px; border-radius: 999px; font-size: 11px; font-weight: 700;
    }}
    .pill-RETIRE {{ background: rgba(239, 68, 68, 0.16); color: #fca5a5; }}
    .pill-CONSOLIDATE {{ background: rgba(167, 139, 250, 0.16); color: #ddd6fe; }}
    .pill-RE-ARCHITECT {{ background: rgba(245, 158, 11, 0.16); color: #fde68a; }}
    .pill-MIGRATE {{ background: rgba(34, 197, 94, 0.16); color: #86efac; }}
    .pill-sys {{ background: var(--surface-2); color: var(--muted); border: 1px solid var(--border); }}
    code {{
      font-family: ui-monospace, SFMono-Regular, Menlo, Consolas, monospace;
      font-size: 12px; background: var(--surface-2); padding: 2px 6px; border-radius: 4px;
    }}
    .two-col {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(360px, 1fr)); gap: 18px; }}
    .card {{
      background: var(--surface-2); border: 1px solid var(--border); border-radius: 10px; padding: 16px 18px;
    }}
    .card h3 {{ margin: 0 0 10px; font-size: 15px; }}
    .bar-row {{ margin-bottom: 14px; }}
    .bar-label {{ display: flex; justify-content: space-between; font-size: 13px; margin-bottom: 5px; }}
    .bar-track {{ height: 14px; background: #0d1627; border-radius: 999px; overflow: hidden; border: 1px solid var(--border); }}
    .bar-fill {{ height: 100%; border-radius: 999px; }}
    .drawer {{
      margin-top: 16px; background: #0d1627; border: 1px solid var(--accent);
      border-radius: 10px; padding: 16px 18px; display: none;
    }}
    .drawer.open {{ display: block; }}
    .step-list {{ margin: 10px 0 0; padding-left: 20px; font-size: 13px; }}
    .step-list li {{ margin-bottom: 6px; }}
    .arch-box {{
      font-family: ui-monospace, SFMono-Regular, Menlo, Consolas, monospace;
      font-size: 12px; white-space: pre-wrap; background: #0d1627;
      padding: 14px; border-radius: 8px; border: 1px solid var(--border); color: #cbd5e1;
    }}
    .footer-note {{ color: var(--muted); font-size: 12px; text-align: center; margin-top: 28px; }}
  </style>
</head>
<body>
  <div class="container">
    <header>
      <div>
        <h1>Aviva Jenkins + ADO → GitHub Actions Proof</h1>
        <p class="subtitle">
          {inv['estate_context']['customer_slice']} &bull; Snapshot {inv['snapshot_date']} &bull; Target ADO → GitHub starts {inv['estate_context']['target_ado_to_github_start']}
        </p>
      </div>
      <span class="badge">Analyze &bull; Deduplicate &bull; Standardize &bull; Prove</span>
    </header>

    <div class="kpi-grid">
      <div class="kpi">
        <div class="kpi-label">Legacy Estate Analyzed</div>
        <div class="kpi-val">{s['total_legacy_items']}</div>
        <div class="kpi-sub">{s['jenkins_jobs']} Jenkins jobs + {s['ado_pipelines']} ADO pipelines</div>
      </div>
      <div class="kpi">
        <div class="kpi-label">Obsolete / Retired</div>
        <div class="kpi-val" style="color: var(--red)">{s['retired_items']} ({s['retired_pct']}%)</div>
        <div class="kpi-sub">Bitbucket-era, disabled, or 0 runs in 90d</div>
      </div>
      <div class="kpi">
        <div class="kpi-label">Consolidated Pattern</div>
        <div class="kpi-val" style="color: var(--purple)">{s['consolidated_items']} → 1</div>
        <div class="kpi-sub">80% reduction via reusable-java-service.yml</div>
      </div>
      <div class="kpi">
        <div class="kpi-label">ADO ↔ Jenkins Chains</div>
        <div class="kpi-val" style="color: var(--amber)">{s['ping_pong_chains']}</div>
        <div class="kpi-sub">3-hop ping-pong chains collapsed to native GHA</div>
      </div>
      <div class="kpi">
        <div class="kpi-label">Artifactory #49 Load Drop</div>
        <div class="kpi-val" style="color: var(--green)">-{imp['cold_request_reduction_pct']}% / -{imp['warm_request_reduction_pct']}%</div>
        <div class="kpi-sub">Cold faulted run / warm cache re-run</div>
      </div>
    </div>

    <div class="section">
      <h2>1. Live Proof: Artifactory 50-Artifact #49 Failure Resilience</h2>
      <p class="subtitle section-desc">
        Reproduces Aviva's real Artifactory incident against a local mock HTTP server: 50 artifacts fetched where #49 returns HTTP 503 twice before recovering.
      </p>
      <div class="two-col">
        <div class="card">
          <h3>Artifactory HTTP Requests Under Fault (#49 returns 503 x2)</h3>
          <div class="bar-row">
            <div class="bar-label">
              <span><strong>Legacy Jenkins Rollback Loop</strong> ({leg['rollbacks']} rollbacks, {leg['wasted_downloads']} wasted downloads)</span>
              <span style="color: var(--red); font-weight: 700;">{leg['total_http_requests']} reqs</span>
            </div>
            <div class="bar-track"><div class="bar-fill" style="width: 100%; background: var(--red);"></div></div>
          </div>
          <div class="bar-row">
            <div class="bar-label">
              <span><strong>Target GHA Reusable Action (Cold Run)</strong> (0 rollbacks, retries #49 only)</span>
              <span style="color: var(--accent); font-weight: 700;">{cold['total_http_requests']} reqs (-{imp['cold_request_reduction_pct']}%)</span>
            </div>
            <div class="bar-track"><div class="bar-fill" style="width: {round(cold['total_http_requests']/leg['total_http_requests']*100, 1)}%; background: var(--accent);"></div></div>
          </div>
          <div class="bar-row">
            <div class="bar-label">
              <span><strong>Target GHA Reusable Action (Warm Cache)</strong> ({warm['cache_hits']}/50 cache hits)</span>
              <span style="color: var(--green); font-weight: 700;">{warm['total_http_requests']} reqs (-{imp['warm_request_reduction_pct']}%)</span>
            </div>
            <div class="bar-track"><div class="bar-fill" style="width: 2%; background: var(--green);"></div></div>
          </div>
        </div>
        <div class="card">
          <h3>Standardized Reusable Components Built</h3>
          <table>
            <thead><tr><th>Legacy Sprawl</th><th>Target Reusable Component</th><th>Controls Enforced</th></tr></thead>
            <tbody>
              <tr>
                <td>4 bespoke Artifactory styles<br><span style="color:var(--muted)">({', '.join(s['legacy_artifactory_implementations'])})</span></td>
                <td><code>.github/actions/artifactory-fetch</code><br><code>.github/actions/artifactory-publish</code></td>
                <td>Per-item timeout, exponential backoff retry, GHA cache, partial-resume, SHA-256 checksum</td>
              </tr>
              <tr>
                <td>3 bespoke Checkmarx styles<br><span style="color:var(--muted)">({', '.join(s['legacy_checkmarx_implementations'])})</span></td>
                <td><code>.github/actions/checkmarx-scan</code><br><code>reusable-checkmarx-gate.yml</code></td>
                <td>Unified preset, zero silent <code>|| true</code> bypasses, timeout & retry</td>
              </tr>
              <tr>
                <td>5 duplicated Java build jobs + ADO deploy chains</td>
                <td><code>reusable-java-service.yml</code></td>
                <td>15-line caller workflows, native GitHub Environments, least-privilege permissions</td>
              </tr>
            </tbody>
          </table>
        </div>
      </div>
    </div>

    <div class="section">
      <h2>2. Estate Discovery &amp; Distilled Step-by-Step Specifications</h2>
      <p class="subtitle section-desc">
        Click any row to inspect its distilled canonical step-by-step specification, capability signature, and detected findings.
      </p>
      <div class="tabs" id="filterTabs">
        <button class="tab-btn active" data-filter="ALL">All ({s['total_legacy_items']})</button>
        <button class="tab-btn" data-filter="RETIRE">Retire ({s['retired_items']})</button>
        <button class="tab-btn" data-filter="CONSOLIDATE">Consolidate ({s['consolidated_items']})</button>
        <button class="tab-btn" data-filter="RE-ARCHITECT">Re-architect ({s['rearchitected_items']})</button>
        <button class="tab-btn" data-filter="MIGRATE">Migrate ({s['migrated_items']})</button>
      </div>
      <table>
        <thead>
          <tr>
            <th>System</th>
            <th>Job / Pipeline</th>
            <th>Runs (90d)</th>
            <th>Disposition</th>
            <th>Wave</th>
            <th>Target Workflow</th>
            <th>Key Findings</th>
          </tr>
        </thead>
        <tbody id="estateBody"></tbody>
      </table>
      <div class="drawer" id="specDrawer">
        <div style="display:flex; justify-content:space-between; align-items:center;">
          <h3 id="drawerTitle" style="margin:0;"></h3>
          <button class="tab-btn" onclick="document.getElementById('specDrawer').classList.remove('open')">Close</button>
        </div>
        <p id="drawerMeta" style="color:var(--muted); font-size:13px; margin:6px 0;"></p>
        <div id="drawerSig" style="margin:8px 0;"></div>
        <ol class="step-list" id="drawerSteps"></ol>
      </div>
    </div>

    <div class="section">
      <h2>3. Cross-System Architecture: Before (ADO ↔ Jenkins) vs. After (Reusable GHA)</h2>
      <div class="two-col">
        <div class="card">
          <h3>Before: Hybrid ADO ↔ Jenkins Ping-Pong</h3>
          <div class="arch-box">ADO: ado-underwriting-ci
  └─(JenkinsQueueJob@2)─▶ JENKINS: underwriting-rules-engine
                             └─(az pipelines run)─▶ ADO: ado-underwriting-uat-gate

JENKINS: motor/home/travel/pet-quotes-build (x4 copy-pasted)
  └─(az pipelines run)─▶ ADO: ado-motor-release
                            └─(JenkinsQueueJob@2)─▶ JENKINS: claims-bundle-packager
                                                       └─(50x raw curl + rollback!)─▶ Artifactory</div>
        </div>
        <div class="card">
          <h3>After: Native Composed GitHub Actions</h3>
          <div class="arch-box">.github/workflows/underwriting-end-to-end.yml
  └─(workflow_call)─▶ reusable-java-service.yml
                        ├─ .github/actions/checkmarx-scan
                        ├─ .github/actions/artifactory-publish
                        └─ GitHub Environment: uk-gi-underwriting-uat

.github/workflows/{{motor,home,travel,pet}}-quotes.yml (15 lines each)
  └─(workflow_call)─▶ reusable-java-service.yml

.github/workflows/claims-bundle-release.yml
  ├─ reusable-checkmarx-gate.yml
  └─ reusable-artifactory-bundle.yml
       └─ .github/actions/artifactory-fetch (timeout + retry + cache)</div>
        </div>
      </div>
    </div>

    <div class="section">
      <h2>4. Extrapolating to Aviva's ~{est_total:,} Jenkins Jobs (Walk → Jog → Run)</h2>
      <p class="subtitle section-desc">
        Illustrative projection applying the ratios discovered in this 17-item slice to an ~{est_total:,}-job estate ahead of the 2027 ADO → GitHub transition.
      </p>
      <table>
        <thead><tr><th>Phase</th><th>What Devin Does</th><th>Projected Impact at ~{est_total:,} Jobs</th></tr></thead>
        <tbody>
          <tr>
            <td><strong>Discover &amp; Distil</strong></td>
            <td>Parses Jenkinsfiles, Freestyle XML, shared Groovy libs, ADO YAML, and run telemetry into step-by-step specs and dependency graphs.</td>
            <td>Identifies ~<strong>{retired_est:,}</strong> obsolete/dead jobs ({s['retired_pct']}%) to retire instead of migrating.</td>
          </tr>
          <tr>
            <td><strong>Walk (Reusable Core)</strong></td>
            <td>Co-designs hardened reusable actions &amp; workflows (Artifactory, Checkmarx, Java/Node/Python templates) with Aviva platform engineers.</td>
            <td>Eliminates bespoke CLI/curl sprawl; wraps high-load integrations with timeouts, retries, and caching.</td>
          </tr>
          <tr>
            <td><strong>Jog (Codify Playbook)</strong></td>
            <td>Encodes Aviva's security gates, naming conventions, and verification harness into <code>.devin/skills/migrate-cicd-unit/SKILL.md</code>.</td>
            <td>Consolidates ~<strong>{consolidated_est:,}</strong> duplicated pipelines onto thin 15-line callers.</td>
          </tr>
          <tr>
            <td><strong>Run (Wave Fan-out)</strong></td>
            <td>Dynamic workflow fans out parallel Devin sessions per business domain / wave (~<strong>{active_est:,}</strong> active items), opening validated PRs with evidence.</td>
            <td>Reviewable PRs + automated guardrail validation without hand-converting tens of thousands of jobs.</td>
          </tr>
        </tbody>
      </table>
    </div>

    <p class="footer-note">
      Generated automatically from <code>migration/scope/inventory.json</code> and <code>migration/evidence/artifactory_proof.json</code>.
      Artifactory metrics are measured against a local mock HTTP server reproducing the #49 failure mode.
    </p>
  </div>

  <script>
    const DATA = {embedded_data};
    const items = DATA.inventory.items;
    const tbody = document.getElementById('estateBody');
    const drawer = document.getElementById('specDrawer');

    function renderTable(filter) {{
      tbody.innerHTML = '';
      const filtered = filter === 'ALL' ? items : items.filter(i => i.disposition === filter);
      filtered.forEach(item => {{
        const tr = document.createElement('tr');
        tr.className = 'clickable';
        const runs = (item.telemetry && item.telemetry.runs_last_90d !== undefined) ? item.telemetry.runs_last_90d : 0;
        const findings = item.findings.map(f => f.summary).join('; ') || '—';
        const target = item.target_workflow ? `<code>${{item.target_workflow}}</code>` : '<span style="color:var(--muted)">(retire)</span>';
        tr.innerHTML = `
          <td><span class="pill pill-sys">${{item.system.toUpperCase()}}</span></td>
          <td><strong>${{item.name}}</strong><br><span style="color:var(--muted);font-size:11px">${{item.format}}</span></td>
          <td>${{runs}}</td>
          <td><span class="pill pill-${{item.disposition}}">${{item.disposition}}</span></td>
          <td>${{item.wave}}</td>
          <td>${{target}}</td>
          <td style="font-size:12px;color:var(--muted)">${{findings}}</td>
        `;
        tr.addEventListener('click', () => openDrawer(item));
        tbody.appendChild(tr);
      }});
    }}

    function openDrawer(item) {{
      document.getElementById('drawerTitle').textContent = `Distilled Step Specification: ${{item.id}} (${{item.disposition}})`;
      document.getElementById('drawerMeta').textContent = `Source: ${{item.source_path}} | Rationale: ${{item.rationale}}`;
      document.getElementById('drawerSig').innerHTML = `Capability Signature: <code>${{item.capability_signature.join(' → ') || 'none'}}</code>`;
      const ol = document.getElementById('drawerSteps');
      ol.innerHTML = '';
      item.steps.forEach(st => {{
        const li = document.createElement('li');
        const std = st.standardization_target ? ` → target: <code>${{st.standardization_target}}</code>` : '';
        li.innerHTML = `<strong>${{st.capability}}</strong> (<code>${{st.tool}}</code>): ${{st.details}}${{std}}`;
        ol.appendChild(li);
      }});
      drawer.classList.add('open');
      drawer.scrollIntoView({{ behavior: 'smooth', block: 'nearest' }});
    }}

    document.querySelectorAll('#filterTabs .tab-btn').forEach(btn => {{
      btn.addEventListener('click', () => {{
        document.querySelectorAll('#filterTabs .tab-btn').forEach(b => b.classList.remove('active'));
        btn.classList.add('active');
        renderTable(btn.dataset.filter);
      }});
    }});

    renderTable('ALL');
  </script>
</body>
</html>
"""
    REPORT_PATH.parent.mkdir(parents=True, exist_ok=True)
    REPORT_PATH.write_text(html, encoding="utf-8")
    return REPORT_PATH


def main() -> None:
    path = build_report()
    print(f"Wrote interactive report to {path.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
