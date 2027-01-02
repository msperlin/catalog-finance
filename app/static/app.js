/* Shared client-side interactivity for Data Catalog for Finance:
 * - Light/Dark theme toggle (persisted in localStorage)
 * - Global Cmd/Ctrl+K quick search palette (lazy-loaded /api/search-index.json)
 * - Global Research Stack Builder (persisted in localStorage, max 6 sources)
 * - Zero-dependency syntax highlighter (Python, R, JSON, BibTeX, bash/curl, YAML)
 * - Global code tab switching, copy buttons, modal helpers, and live endpoint preview
 */
(function () {
  "use strict";

  const STACK_STORAGE_KEY = "cf-stack";
  const THEME_STORAGE_KEY = "cf-theme";
  const MAX_STACK = 6;

  function esc(str) {
    return String(str == null ? "" : str).replace(/[&<>"']/g, (c) => ({
      "&": "&amp;",
      "<": "&lt;",
      ">": "&gt;",
      '"': "&quot;",
      "'": "&#39;",
    }[c]));
  }

  function openModal(id) {
    document.getElementById(id)?.classList.add("open");
  }

  function closeModal(id) {
    document.getElementById(id)?.classList.remove("open");
  }

  function closeAllModals() {
    document.querySelectorAll(".modal-backdrop.open").forEach((m) => m.classList.remove("open"));
  }

  // --- Theme toggle ---
  function currentTheme() {
    const attr = document.documentElement.dataset.theme;
    if (attr === "dark" || attr === "light") return attr;
    return window.matchMedia && window.matchMedia("(prefers-color-scheme: dark)").matches ? "dark" : "light";
  }

  function syncThemeButton() {
    const btn = document.getElementById("theme-toggle-btn");
    if (!btn) return;
    const isDark = currentTheme() === "dark";
    btn.innerHTML = isDark ? "&#9728;" : "&#9790;";
    btn.title = isDark ? "Switch to light mode" : "Switch to dark mode";
    btn.setAttribute("aria-label", btn.title);
  }

  function initThemeToggle() {
    const btn = document.getElementById("theme-toggle-btn");
    syncThemeButton();
    if (!btn) return;
    btn.addEventListener("click", () => {
      const next = currentTheme() === "dark" ? "light" : "dark";
      document.documentElement.dataset.theme = next;
      try {
        localStorage.setItem(THEME_STORAGE_KEY, next);
      } catch (_) {}
      syncThemeButton();
    });
  }

  // --- Zero-dependency syntax highlighter ---
  const PY_KW = /\b(import|from|as|def|return|for|in|if|elif|else|with|try|except|lambda|True|False|None|and|or|not|class)\b/g;
  const R_KW = /\b(library|function|if|else|for|in|return|TRUE|FALSE|NULL|NA|c|list)\b/g;

  function highlightLine(raw, lang) {
    const escaped = esc(raw);
    if (!raw.trim()) return escaped;

    if (lang === "python" || lang === "r" || lang === "bash" || lang === "curl" || lang === "yaml") {
      if (raw.trimStart().startsWith("#")) {
        return `<span class="tok-com">${escaped}</span>`;
      }
    }

    if (lang === "json") {
      return escaped.replace(
        /(&quot;[^&]*?&quot;)(\s*:)?|\b(true|false|null)\b|\b(-?\d+(?:\.\d+)?)\b/g,
        (m, str, colon, bool, num) => {
          if (str && colon) return `<span class="tok-key">${str}</span>${colon}`;
          if (str) return `<span class="tok-str">${str}</span>`;
          if (bool) return `<span class="tok-kw">${bool}</span>`;
          if (num) return `<span class="tok-num">${num}</span>`;
          return m;
        }
      );
    }

    if (lang === "bibtex") {
      return escaped
        .replace(/^(@\w+)(\{)([^,]+)(,)?/, '<span class="tok-kw">$1</span>$2<span class="tok-key">$3</span>$4')
        .replace(/^(\s*)([a-zA-Z_]+)(\s*=)/, '$1<span class="tok-key">$2</span>$3');
    }

    if (lang === "yaml") {
      return escaped.replace(/^(\s*(?:-\s+)?)([a-zA-Z0-9_-]+)(:)/, '$1<span class="tok-key">$2</span>$3');
    }

    if (lang === "python" || lang === "r" || lang === "bash" || lang === "curl") {
      const commentSplit = escaped.match(/^(.*?)(\s+#.*)$/);
      let codePart = commentSplit ? commentSplit[1] : escaped;
      const comPart = commentSplit ? `<span class="tok-com">${commentSplit[2]}</span>` : "";

      const strings = [];
      codePart = codePart.replace(/(&quot;(?:\\.|[^&]|&(?!quot;))*?&quot;|&#39;(?:\\.|[^&]|&(?!#39;))*?&#39;)/g, (m) => {
        const idx = strings.push(`<span class="tok-str">${m}</span>`) - 1;
        return `\u0000S${idx}\u0000`;
      });

      if (lang === "python") {
        codePart = codePart.replace(PY_KW, '<span class="tok-kw">$1</span>');
      } else if (lang === "r") {
        codePart = codePart.replace(R_KW, '<span class="tok-kw">$1</span>');
      } else {
        codePart = codePart.replace(/\b(curl|head|grep|jq|uvx|npx|pip|python|claude)\b/g, '<span class="tok-kw">$1</span>');
      }

      codePart = codePart.replace(/\b(\d+(?:\.\d+)?)\b/g, '<span class="tok-num">$1</span>');
      codePart = codePart.replace(/\u0000S(\d+)\u0000/g, (_, i) => strings[Number(i)]);
      return codePart + comPart;
    }

    return escaped;
  }

  function highlightCode(root = document) {
    const els = root.querySelectorAll("[data-highlight]:not([data-highlighted])");
    els.forEach((el) => {
      const lang = (el.dataset.lang || el.dataset.highlight || "").toLowerCase();
      if (!lang || lang === "prompt" || lang === "mcp" || lang === "text" || lang === "csv") return;
      const raw = el.textContent || "";
      const html = raw.split("\n").map((line) => highlightLine(line, lang)).join("\n");
      el.innerHTML = html;
      el.dataset.highlighted = "1";
    });
  }

  // --- Research Stack Builder (localStorage-backed) ---
  function loadStackIds() {
    try {
      const raw = localStorage.getItem(STACK_STORAGE_KEY);
      const arr = raw ? JSON.parse(raw) : [];
      return Array.isArray(arr) ? arr.filter((x) => typeof x === "string").slice(0, MAX_STACK) : [];
    } catch (_) {
      return [];
    }
  }

  let stackIds = new Set(loadStackIds());
  let lastStackPayload = null;
  let activeStackTab = "compare";
  let activeStackMcpClient = "claude_desktop";

  function saveStackIds() {
    try {
      localStorage.setItem(STACK_STORAGE_KEY, JSON.stringify(Array.from(stackIds)));
    } catch (_) {}
  }

  function updateStackUI() {
    const bar = document.getElementById("compare-bar");
    const barText = document.getElementById("compare-bar-text");
    const count = stackIds.size;
    if (bar) bar.classList.toggle("visible", count > 0);
    if (barText) barText.textContent = `${count}/${MAX_STACK} in Research Stack`;

    document.querySelectorAll(".compare-toggle-btn, [data-stack-id]").forEach((btn) => {
      const id = btn.dataset.compareId || btn.dataset.stackId;
      if (!id) return;
      const selected = stackIds.has(id);
      btn.classList.toggle("active", selected);
      if (btn.classList.contains("row-stack-btn")) {
        btn.textContent = selected ? "✓ Stack" : "+ Stack";
        btn.title = selected ? "Remove from Research Stack" : "Add to Research Stack";
      } else {
        btn.textContent = selected ? "In Stack" : "+ Add to Stack";
      }
    });
  }

  function extractPackages(sources) {
    const pySet = new Set();
    const rSet = new Set();
    const pyKnown = ["yfinance", "pandas", "requests", "edgartools", "python-bcb", "pyield", "rfbpy", "fredapi", "duckdb", "polars", "pyarrow", "huggingface_hub", "wbgapi", "sdmx1", "ipeadatapy", "sidrapy", "ccxt", "httpx", "xbrl-filings-api", "eodhd", "polygon-api-client", "twelvedata", "alpaca-py", "entsoe-py", "basedosdados", "cot_reports", "jquants-api-client", "edinet-tools", "dune-client", "py-clob-client", "kalshi-python", "eurostat", "dbnomics"];
    const rKnown = ["yfR", "quantmod", "rb3", "GetDFPData2", "GetFREData", "GetBCBData", "GetTDData", "GetCVMData", "rbcb", "fredr", "WDI", "imfr", "rsdmx", "ipeadatar", "sidrar", "httr2", "jsonlite", "arrow", "readr", "readxl", "dplyr", "blsR", "frenchdata", "edgarWebR", "alphavantager", "basedosdados", "eurostat", "rdbnomics", "rnassqs", "patentsview", "gdeltr2"];

    for (const s of sources) {
      const pyText = (s.access.python || []).join(" ");
      const rText = (s.access.r || []).join(" ");
      for (const pkg of pyKnown) {
        if (pyText.toLowerCase().includes(pkg.toLowerCase())) pySet.add(pkg);
      }
      for (const pkg of rKnown) {
        if (new RegExp(`\\b${pkg}\\b`, "i").test(rText)) rSet.add(pkg);
      }
    }
    return {
      python: Array.from(pySet).sort(),
      r: Array.from(rSet).sort(),
    };
  }

  function renderStackPanel() {
    const container = document.getElementById("stack-panel-content");
    if (!container) return;
    if (!lastStackPayload || !lastStackPayload.sources.length) {
      container.innerHTML = `<p style="color:var(--muted);font-size:var(--text-sm)">Select one or more data sources to build your research stack.</p>`;
      return;
    }

    const items = lastStackPayload.sources;
    if (activeStackTab === "compare") {
      const rows = [
        ["Region", (s) => s.region.join(", ")],
        ["Auth", (s) => s.auth + (s.auth_note ? ` (${s.auth_note})` : "")],
        ["Health", (s) => s.health_status ? s.health_status.category_label : "Unchecked"],
        ["License", (s) => (s.license ? s.license.replace(/-/g, " ") : "—")],
        ["Redistribution", (s) => (s.redistribution ? s.redistribution.replace(/-/g, " ") : "—")],
        ["Frequency", (s) => (s.frequency || []).join(", ") || "—"],
        ["History from", (s) => (s.history_start ? String(s.history_start) : "—")],
        ["Survivorship-free", (s) => (s.survivorship_bias_free === true ? "Yes" : s.survivorship_bias_free === false ? "No" : "—")],
        ["Point-in-time", (s) => (s.point_in_time === true ? "Yes" : s.point_in_time === false ? "No" : "—")],
        ["Python", (s) => (s.access.python || []).join(", ") || "—"],
        ["R", (s) => (s.access.r || []).join(", ") || "—"],
        ["MCP", (s) => (s.access.mcp || []).join(", ") || "—"],
        ["Gotchas", (s) => (s.gotchas || []).join(" · ") || "—"],
      ];
      let html = `<div class="table-wrap"><table><thead><tr><th>Attribute</th>`;
      for (const s of items) {
        html += `<th><a href="/sources/${esc(s.id)}">${esc(s.name)}</a> <button type="button" class="stack-rm-btn" data-remove-stack="${esc(s.id)}" title="Remove">&times;</button></th>`;
      }
      html += `</tr></thead><tbody>`;
      for (const [label, fn] of rows) {
        html += `<tr><td><strong>${esc(label)}</strong></td>`;
        for (const s of items) html += `<td>${esc(fn(s))}</td>`;
        html += `</tr>`;
      }
      html += `</tbody></table></div>`;
      container.innerHTML = html;
      return;
    }

    if (activeStackTab === "bibtex") {
      const bib = lastStackPayload.combined_bibtex || "";
      container.innerHTML = `
        <div style="display:flex;justify-content:space-between;align-items:center;gap:0.5rem;flex-wrap:wrap">
          <span style="font-size:var(--text-sm);color:var(--muted)">Combined BibTeX references for ${items.length} sources (auto-generated fallback used when curated BibTeX is missing).</span>
          <div style="display:flex;gap:0.4rem">
            <button type="button" class="mini-btn" id="stack-download-bib">Download .bib</button>
            <button type="button" class="btn-primary copy-btn" data-copy-target="#stack-bib-pre">Copy BibTeX</button>
          </div>
        </div>
        <pre class="export-pre" id="stack-bib-pre" data-highlight="bibtex">${esc(bib)}</pre>
      `;
      highlightCode(container);
      document.getElementById("stack-download-bib")?.addEventListener("click", () => {
        const blob = new Blob([bib + "\n"], { type: "application/x-bibtex" });
        const a = document.createElement("a");
        a.href = URL.createObjectURL(blob);
        a.download = "catalog-finance-stack.bib";
        a.click();
        URL.revokeObjectURL(a.href);
      });
      return;
    }

    if (activeStackTab === "install") {
      const pkgs = extractPackages(items);
      const pipCmd = pkgs.python.length ? `pip install ${pkgs.python.join(" ")}` : "# No common PyPI packages detected — see individual source pages.";
      const rCmd = pkgs.r.length ? `install.packages(c(${pkgs.r.map((p) => `"${p}"`).join(", ")}))` : "# No CRAN packages detected — see individual source pages.";
      container.innerHTML = `
        <div class="code-box">
          <div class="code-tabs">
            <span class="example-label">Python (pip)</span>
            <button type="button" class="copy-btn" data-copy-target="#stack-pip-pre">Copy</button>
          </div>
          <div class="code-panel active"><pre id="stack-pip-pre" data-highlight="bash">${esc(pipCmd)}</pre></div>
        </div>
        <div class="code-box" style="margin-top:0.85rem">
          <div class="code-tabs">
            <span class="example-label">R (CRAN)</span>
            <button type="button" class="copy-btn" data-copy-target="#stack-r-pre">Copy</button>
          </div>
          <div class="code-panel active"><pre id="stack-r-pre" data-highlight="r">${esc(rCmd)}</pre></div>
        </div>
      `;
      highlightCode(container);
      return;
    }

    if (activeStackTab === "agent") {
      const lines = [
        "# Research Stack Context (Data Catalog for Finance)",
        "",
        "Prefer zero-auth structured APIs and respect rate limits. Selected sources:",
        "",
      ];
      for (const s of items) {
        lines.push(`## ${s.name} (\`${s.id}\`) [${s.region.join(", ")}] · \`${s.auth}\``);
        lines.push(s.summary);
        if (s.auth_note) lines.push(`- Auth/Rate: ${s.auth_note}`);
        if (s.access.python.length) lines.push(`- Python: ${s.access.python.join(", ")}`);
        if (s.access.r.length) lines.push(`- R: ${s.access.r.join(", ")}`);
        if (s.access.mcp.length) lines.push(`- MCP: ${s.access.mcp.join(", ")}`);
        if (s.endpoints.length) lines.push(`- Endpoint: ${s.endpoints[0].url}`);
        if (s.gotchas.length) lines.push(`- Gotcha: ${s.gotchas[0]}`);
        lines.push("");
      }
      const cfgs = lastStackPayload.mcp_configs || {};
      const cfgText =
        activeStackMcpClient === "claude_code"
          ? String(cfgs.claude_code || "")
          : JSON.stringify(cfgs[activeStackMcpClient] || {}, null, 2);
      const cfgLang = activeStackMcpClient === "claude_code" ? "bash" : "json";

      container.innerHTML = `
        <div class="code-box">
          <div class="code-tabs">
            <span class="example-label">AI Agent System Prompt (Markdown)</span>
            <button type="button" class="copy-btn" data-copy-target="#stack-prompt-pre">Copy</button>
          </div>
          <div class="code-panel active"><pre id="stack-prompt-pre" style="white-space:pre-wrap;font-family:var(--sans)">${esc(lines.join("\n"))}</pre></div>
        </div>
        <div class="code-box" style="margin-top:0.85rem">
          <div class="code-tabs">
            <div class="tab-group">
              <span class="example-label">MCP config (${lastStackPayload.mcp_servers.length})</span>
              ${[
                ["claude_desktop", "Claude Desktop"],
                ["cursor", "Cursor"],
                ["vscode", "VS Code"],
                ["claude_code", "Claude Code CLI"],
              ].map(([k, lbl]) => `<button type="button" class="tab-btn stack-mcp-tab${activeStackMcpClient === k ? " active" : ""}" data-mcp-client="${k}">${lbl}</button>`).join("")}
            </div>
            <button type="button" class="copy-btn" data-copy-target="#stack-mcp-pre">Copy</button>
          </div>
          <div class="code-panel active"><pre id="stack-mcp-pre" data-highlight="${cfgLang}">${esc(cfgText)}</pre></div>
        </div>
      `;
      highlightCode(container);
    }
  }

  async function openStackBuilder() {
    if (stackIds.size === 0) return;
    const container = document.getElementById("stack-panel-content");
    if (container) container.innerHTML = `<p style="color:var(--muted);font-size:var(--text-sm)">Loading stack details...</p>`;
    openModal("stack-modal");
    try {
      const resp = await fetch(`/api/stack?ids=${encodeURIComponent(Array.from(stackIds).join(","))}`);
      lastStackPayload = await resp.json();
      renderStackPanel();
    } catch (_) {
      if (container) container.innerHTML = `<p style="color:var(--red);font-size:var(--text-sm)">Failed to load stack details.</p>`;
    }
  }

  function initStackBuilder() {
    updateStackUI();
    document.getElementById("open-compare-btn")?.addEventListener("click", openStackBuilder);
    document.getElementById("clear-compare-btn")?.addEventListener("click", () => {
      stackIds.clear();
      saveStackIds();
      updateStackUI();
    });

    document.querySelectorAll("[data-stack-tab]").forEach((btn) => {
      btn.addEventListener("click", () => {
        activeStackTab = btn.dataset.stackTab;
        document.querySelectorAll("[data-stack-tab]").forEach((b) => b.classList.toggle("active", b === btn));
        renderStackPanel();
      });
    });

    document.addEventListener("click", (e) => {
      const mcpTab = e.target.closest(".stack-mcp-tab");
      if (mcpTab) {
        activeStackMcpClient = mcpTab.dataset.mcpClient;
        renderStackPanel();
        return;
      }

      const rmBtn = e.target.closest(".stack-rm-btn");
      if (rmBtn) {
        stackIds.delete(rmBtn.dataset.removeStack);
        saveStackIds();
        updateStackUI();
        if (stackIds.size === 0) closeModal("stack-modal");
        else openStackBuilder();
        return;
      }

      const btn = e.target.closest(".compare-toggle-btn, [data-stack-id]");
      if (!btn) return;
      e.preventDefault();
      e.stopPropagation();
      const id = btn.dataset.compareId || btn.dataset.stackId;
      if (!id) return;
      if (stackIds.has(id)) {
        stackIds.delete(id);
      } else {
        if (stackIds.size >= MAX_STACK) {
          stackIds.delete(stackIds.values().next().value);
        }
        stackIds.add(id);
      }
      saveStackIds();
      updateStackUI();
    });
  }

  // --- Global Cmd/Ctrl+K Palette ---
  let cmdkItemsCache = null;
  let cmdkFiltered = [];
  let cmdkActiveIdx = 0;

  async function ensureCmdkIndex() {
    if (cmdkItemsCache) return cmdkItemsCache;
    const resp = await fetch("/api/search-index.json");
    const data = await resp.json();
    cmdkItemsCache = [
      ...data.sources.map((s) => ({
        kind: "Source",
        title: s.name,
        sub: `${s.region.join(", ")} · ${s.auth}`,
        href: `/sources/${s.id}`,
        hay: `${s.name} ${s.id} ${s.summary} ${s.region.join(" ")} ${(s.tags || []).join(" ")}`.toLowerCase(),
      })),
      ...data.topics.map((t) => ({
        kind: "Topic",
        title: t.title,
        sub: `${t.count} sources`,
        href: `/topics/${t.slug}`,
        hay: `${t.title} ${t.slug} topic`.toLowerCase(),
      })),
      ...data.recipes.map((r) => ({
        kind: "Recipe",
        title: r.title,
        sub: (r.region || []).join(", "),
        href: `/recipes#recipe-${r.slug}`,
        hay: `${r.title} ${r.summary} recipe`.toLowerCase(),
      })),
      ...data.routing.map((r) => ({
        kind: "Matrix",
        title: r.need,
        sub: `${r.source} (${r.region})`,
        href: `/routing?q=${encodeURIComponent(r.need.split(" ").slice(0, 3).join(" "))}`,
        hay: `${r.need} ${r.source} ${r.region} routing matrix`.toLowerCase(),
      })),
      ...data.tools.map((t) => ({
        kind: "Tool",
        title: t.title,
        sub: t.sub,
        href: t.href,
        hay: `${t.title} ${t.sub}`.toLowerCase(),
      })),
      ...data.concepts.map((c) => ({
        kind: "Concept",
        title: c.title,
        sub: "Concepts guide",
        href: `/concepts#concept-${c.slug}`,
        hay: `${c.title} concept`.toLowerCase(),
      })),
      ...data.tutorials.map((t) => ({
        kind: "Tutorial",
        title: t.title,
        sub: "Beginner guide",
        href: `/tutorials#${t.slug}`,
        hay: `${t.title} tutorial`.toLowerCase(),
      })),
    ];
    return cmdkItemsCache;
  }

  function renderCmdkList() {
    const input = document.getElementById("cmdk-input");
    const list = document.getElementById("cmdk-list");
    if (!input || !list || !cmdkItemsCache) return;
    const q = input.value.trim().toLowerCase();
    cmdkFiltered = (q ? cmdkItemsCache.filter((it) => it.hay.includes(q)) : cmdkItemsCache).slice(0, 14);
    cmdkActiveIdx = 0;
    if (!cmdkFiltered.length) {
      list.innerHTML = `<div style="padding:1rem;color:var(--muted);font-size:var(--text-sm)">No matching items.</div>`;
      return;
    }
    list.innerHTML = cmdkFiltered
      .map(
        (it, idx) =>
          `<a class="cmdk-item${idx === 0 ? " active" : ""}" href="${esc(it.href)}"><span><strong>${esc(it.title)}</strong> <span style="color:var(--muted)">${esc(it.sub)}</span></span><span class="cmdk-kind">${esc(it.kind)}</span></a>`
      )
      .join("");
  }

  async function openCmdk() {
    const input = document.getElementById("cmdk-input");
    const list = document.getElementById("cmdk-list");
    if (!input || !list) return;
    input.value = "";
    list.innerHTML = `<div style="padding:1rem;color:var(--muted);font-size:var(--text-sm)">Loading catalog index...</div>`;
    openModal("cmdk-modal");
    setTimeout(() => input.focus(), 20);
    try {
      await ensureCmdkIndex();
      renderCmdkList();
    } catch (_) {
      list.innerHTML = `<div style="padding:1rem;color:var(--red);font-size:var(--text-sm)">Could not load search index.</div>`;
    }
  }

  function initCmdk() {
    document.getElementById("open-cmdk-btn")?.addEventListener("click", openCmdk);
    const input = document.getElementById("cmdk-input");
    const list = document.getElementById("cmdk-list");
    input?.addEventListener("input", renderCmdkList);
    input?.addEventListener("keydown", (e) => {
      if (e.key === "ArrowDown") {
        e.preventDefault();
        cmdkActiveIdx = Math.min(cmdkFiltered.length - 1, cmdkActiveIdx + 1);
      } else if (e.key === "ArrowUp") {
        e.preventDefault();
        cmdkActiveIdx = Math.max(0, cmdkActiveIdx - 1);
      } else if (e.key === "Enter" && cmdkFiltered[cmdkActiveIdx]) {
        e.preventDefault();
        window.location.href = cmdkFiltered[cmdkActiveIdx].href;
        return;
      } else {
        return;
      }
      if (list) {
        Array.from(list.children).forEach((el, i) => el.classList.toggle("active", i === cmdkActiveIdx));
      }
    });
  }

  // --- Global Modals, Tabs, Copy, and Live Preview ---
  function initGlobalEvents() {
    document.querySelectorAll("[data-close-modal]").forEach((btn) => {
      btn.addEventListener("click", () => closeModal(btn.dataset.closeModal));
    });
    document.querySelectorAll(".modal-backdrop").forEach((bd) => {
      bd.addEventListener("click", (e) => {
        if (e.target === bd) bd.classList.remove("open");
      });
    });

    document.addEventListener("keydown", (e) => {
      if ((e.metaKey || e.ctrlKey) && e.key.toLowerCase() === "k") {
        e.preventDefault();
        openCmdk();
      } else if (e.key === "Escape") {
        closeAllModals();
      }
    });

    document.addEventListener("click", async (e) => {
      // Code tab switchers (.ex-tab or .tab-btn inside .code-box / .example-box)
      const exTab = e.target.closest(".ex-tab");
      if (exTab) {
        const box = exTab.closest(".example-box");
        const lang = exTab.dataset.ex;
        box?.querySelectorAll(".ex-tab").forEach((t) => t.classList.toggle("active", t === exTab));
        box?.querySelectorAll(".ex-panel").forEach((p) => p.classList.toggle("active", p.dataset.exPanel === lang));
        const guideLink = box?.querySelector(".example-guide-link");
        if (guideLink && lang !== "curl") guideLink.href = "/tutorials#" + lang;
        return;
      }

      const tabBtn = e.target.closest(".code-box .tab-btn:not(.stack-mcp-tab):not(.export-mcp-tab)");
      if (tabBtn) {
        const box = tabBtn.closest(".code-box");
        const lang = tabBtn.dataset.lang;
        if (lang) {
          box?.querySelectorAll(".tab-btn").forEach((t) => t.classList.toggle("active", t === tabBtn));
          box?.querySelectorAll(".code-panel").forEach((p) => p.classList.toggle("active", p.dataset.lang === lang));
        }
        return;
      }

      // Copy button handler
      const copyBtn = e.target.closest(".copy-btn");
      if (copyBtn) {
        let text = "";
        if (copyBtn.dataset.copyTarget) {
          text = document.querySelector(copyBtn.dataset.copyTarget)?.textContent || "";
        } else if (copyBtn.dataset.copyText) {
          text = copyBtn.dataset.copyText;
        } else {
          const box = copyBtn.closest(".example-box, .code-box");
          text = box?.querySelector(".ex-panel.active pre, .code-panel.active pre")?.textContent || "";
        }
        if (!text) return;
        try {
          await navigator.clipboard.writeText(text);
          const orig = copyBtn.dataset.copyLabel || copyBtn.textContent;
          copyBtn.dataset.copyLabel = orig;
          copyBtn.textContent = "Copied!";
          copyBtn.classList.add("copied");
          setTimeout(() => {
            copyBtn.textContent = orig;
            copyBtn.classList.remove("copied");
          }, 1400);
        } catch (_) {}
        return;
      }

      // Live endpoint preview button handler
      const prevBtn = e.target.closest("[data-preview-btn]");
      if (prevBtn) {
        const sid = prevBtn.dataset.sourceId;
        const idx = prevBtn.dataset.endpointIdx || "0";
        const targetId = prevBtn.dataset.previewTarget;
        const box = targetId
          ? document.getElementById(targetId)
          : prevBtn.closest("section, .row-body")?.querySelector(".preview-box");
        if (!box) return;
        box.hidden = false;
        box.innerHTML = `<div class="preview-meta">Fetching live sample for <code>${esc(sid)}</code>...</div>`;
        try {
          const resp = await fetch(`/api/preview?source_id=${encodeURIComponent(sid)}&endpoint_idx=${encodeURIComponent(idx)}`);
          const data = await resp.json();
          if (!data.ok) {
            box.innerHTML = `<div class="preview-meta" style="color:var(--red)">Preview failed: ${esc(data.error || "Unknown error")}</div>`;
            return;
          }
          const lang = data.format === "json" ? "json" : "csv";
          box.innerHTML = `
            <div class="preview-meta">
              <span><strong style="color:var(--green)">HTTP ${esc(data.status_code)}</strong> &middot; ${esc(data.latency_ms)} ms &middot; ${esc(data.format.toUpperCase())}${data.cached ? " · cached" : ""}${data.truncated ? " · truncated" : ""}</span>
              <button type="button" class="mini-btn" onclick="this.closest('.preview-box').hidden=true">Hide</button>
            </div>
            <pre data-highlight="${lang}">${esc(data.preview)}</pre>
          `;
          highlightCode(box);
        } catch (_) {
          box.innerHTML = `<div class="preview-meta" style="color:var(--red)">Network error contacting preview endpoint.</div>`;
        }
      }
    });
  }

  window.CF = {
    esc,
    openModal,
    closeModal,
    closeAllModals,
    highlightCode,
    updateStackUI,
    openStackBuilder,
  };

  document.addEventListener("DOMContentLoaded", () => {
    initThemeToggle();
    initStackBuilder();
    initCmdk();
    initGlobalEvents();
    highlightCode(document);
  });
})();
