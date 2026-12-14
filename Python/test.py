{% extends "base.html" %}

{% block content %}
<div class="reissue-page">
  <section class="card">
    <h2 class="sec-title">再発行</h2>
    <p class="sec-desc">診断番号を選択（複数可）して再発行すると、その案件で既に印刷されているシールをすべて再印刷し、最後に筐体・付属品シールも出力します。</p>

    <div class="filter-bar">
      <div class="filter-field">
        <label>診断番号</label>
        <input type="text" id="qInput" placeholder="部分一致" autocomplete="off">
      </div>
      <div class="filter-field">
        <label>最終更新日（から）</label>
        <input type="date" id="fromInput">
      </div>
      <div class="filter-field">
        <label>最終更新日（まで）</label>
        <input type="date" id="toInput">
      </div>
      <div class="filter-actions">
        <button class="btn btn-primary btn-icon" id="searchBtn" type="button" aria-label="検索" title="検索">
          <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round">
            <circle cx="11" cy="11" r="7"></circle>
            <line x1="21" y1="21" x2="16.65" y2="16.65"></line>
          </svg>
        </button>
      </div>
    </div>

    <div class="list-banner">
      <span class="list-name">診断番号の一覧</span>
      <span id="overviewCount" class="count-badge">0</span>
      <span class="list-hint">チェックボックスで複数選択できます</span>
    </div>
    <div class="table-scroll table-scroll--tall reissue-overview-scroll">
      <table class="table table-group">
        <thead>
          <tr>
            <th style="width:36px;"><input type="checkbox" id="selectAllCheckbox"></th>
            <th>診断番号</th>
            <th>最終更新日</th>
          </tr>
        </thead>
        <tbody id="overviewTbody"></tbody>
      </table>
    </div>
    <div class="pager">
      <button class="btn" id="prevBtn" disabled>前へ</button>
      <span id="pagerInfo" class="pager-info"></span>
      <button class="btn" id="nextBtn" disabled>次へ</button>
    </div>

    <div class="reissue-action-bar">
      <div id="selectedCount" class="selected-count">選択中：0件</div>
      <button class="btn btn-primary" id="reissueBtn" disabled>選択した案件を再発行</button>
    </div>
  </section>
</div>
{% endblock %}

{% block style %}
.reissue-page { max-width: 900px; margin: 0 auto; }
.filter-bar {
  display: flex; flex-wrap: wrap; gap: 10px; align-items: flex-end;
  padding-bottom: 12px; margin-bottom: 10px;
  border-bottom: 1px solid var(--bg);
}
.filter-field { display: flex; flex-direction: column; gap: 4px; }
.filter-field label { font-size: 12px; font-weight: 600; color: var(--ink-3); }
.filter-field input { height: 40px; font-size: 14px; }
.filter-actions { display: flex; gap: 8px; margin-left: auto; }
.btn-icon { width: var(--btn-h); padding: 0; flex-shrink: 0; }
.count-badge {
  display: inline-block; min-width: 18px; padding: 0 6px;
  background: var(--white); color: var(--ink-2); border: 1px solid var(--line); border-radius: 999px;
  font-size: 12px; font-weight: 700; text-align: center;
}
.list-banner {
  display: flex; align-items: center; gap: 8px; flex-wrap: wrap;
  padding: 8px 14px;
  background: var(--bg); border: 1px solid var(--line); border-left: 4px solid var(--ink-3);
  border-radius: 8px;
  color: var(--ink-2); font-weight: 700;
}
.list-banner .list-name { font-size: 14px; }
.list-banner .list-hint { font-size: 12px; font-weight: 500; color: var(--ink-3); margin-left: 6px; }
.reissue-overview-scroll { max-height: 50vh; }
#overviewTbody tr.selected { background: var(--orange-light); }
.pager {
  display: flex; align-items: center; justify-content: center; gap: 12px;
  padding: 8px 0 2px;
}
.pager-info { font-size: 13px; color: var(--ink-2); min-width: 160px; text-align: center; }

.reissue-action-bar {
  display: flex; align-items: center; justify-content: space-between;
  gap: 12px; margin-top: 14px; padding-top: 12px; border-top: 1px solid var(--bg);
}
.selected-count { font-size: 14px; font-weight: 700; color: var(--ink-2); }
{% endblock %}

{% block scripts %}
<script type="module">
import { appendPrint } from "../static/js/labelPrinter.js";

const qInput        = document.getElementById('qInput');
const fromInput     = document.getElementById('fromInput');
const toInput       = document.getElementById('toInput');
const searchBtn     = document.getElementById('searchBtn');

const overviewTbody = document.getElementById('overviewTbody');
const overviewCount = document.getElementById('overviewCount');
const prevBtn       = document.getElementById('prevBtn');
const nextBtn       = document.getElementById('nextBtn');
const pagerInfo     = document.getElementById('pagerInfo');
const selectAllCheckbox = document.getElementById('selectAllCheckbox');
const selectedCountDiv  = document.getElementById('selectedCount');
const reissueBtn        = document.getElementById('reissueBtn');

const PER_PAGE = 50;
let page  = 1;
let total = 0;
let loading = false;
let currentGroups = []; // このページに表示中の {group_id, diagnosis_number}

// ページをまたいでも選択状態を保持する（group_id → diagnosis_number）
const selected = new Map();

function updateSelectionUI() {
  selectedCountDiv.textContent = `選択中：${selected.size}件`;
  reissueBtn.disabled = selected.size === 0;
  selectAllCheckbox.checked = currentGroups.length > 0 && currentGroups.every(g => selected.has(g.group_id));
}

async function loadOverview() {
  if (loading) return;
  loading = true;
  overviewTbody.innerHTML = `<tr><td colspan="3" class="empty-msg">読み込み中…</td></tr>`;

  const params = new URLSearchParams();
  if (qInput.value.trim())  params.set('q', qInput.value.trim());
  if (fromInput.value)      params.set('from', fromInput.value);
  if (toInput.value)        params.set('to', toInput.value);
  params.set('page', page);
  params.set('per_page', PER_PAGE);

  try {
    const data = await fetch(`/api/seal_groups_overview?${params.toString()}`).then(r => r.json());
    total = data.count;
    overviewCount.textContent = total.toLocaleString('ja-JP');
    overviewTbody.innerHTML = '';
    currentGroups = data.groups.map(g => ({ group_id: g.group_id, diagnosis_number: g.diagnosis_number }));

    if (!data.groups.length) {
      overviewTbody.innerHTML = `<tr><td colspan="3" class="empty-msg">該当する物件はありません。</td></tr>`;
    }
    data.groups.forEach(g => {
      const tr = document.createElement('tr');
      tr.classList.toggle('selected', selected.has(g.group_id));
      const upd = g.last_update ? new Date(g.last_update).toLocaleString('ja-JP') : '―';
      tr.innerHTML = `
        <td><input type="checkbox" ${selected.has(g.group_id) ? 'checked' : ''}></td>
        <td>${g.diagnosis_number}</td>
        <td>${upd}</td>
      `;
      const checkbox = tr.querySelector('input[type=checkbox]');
      function toggle() {
        if (checkbox.checked) selected.set(g.group_id, g.diagnosis_number);
        else selected.delete(g.group_id);
        tr.classList.toggle('selected', checkbox.checked);
        updateSelectionUI();
      }
      checkbox.addEventListener('click', e => e.stopPropagation());
      checkbox.addEventListener('change', toggle);
      tr.addEventListener('click', e => {
        if (e.target === checkbox) return;
        checkbox.checked = !checkbox.checked;
        toggle();
      });
      overviewTbody.appendChild(tr);
    });

    renderPager(data.groups.length);
    updateSelectionUI();
  } catch (err) {
    overviewTbody.innerHTML = `<tr><td colspan="3" class="empty-msg">読み込みに失敗しました</td></tr>`;
    console.error(err);
  } finally {
    loading = false;
  }
}

function renderPager(shownCount) {
  const start = total === 0 ? 0 : (page - 1) * PER_PAGE + 1;
  const end   = (page - 1) * PER_PAGE + shownCount;
  pagerInfo.textContent = `${start.toLocaleString('ja-JP')}–${end.toLocaleString('ja-JP')} / ${total.toLocaleString('ja-JP')} 件`;
  prevBtn.disabled = page <= 1;
  nextBtn.disabled = end >= total;
}

prevBtn.addEventListener('click', () => { if (page > 1) { page--; loadOverview(); } });
nextBtn.addEventListener('click', () => { if (page * PER_PAGE < total) { page++; loadOverview(); } });

function newSearch() { page = 1; loadOverview(); }
searchBtn.addEventListener('click', newSearch);
qInput.addEventListener('blur', newSearch);

selectAllCheckbox.addEventListener('change', () => {
  currentGroups.forEach(g => {
    if (selectAllCheckbox.checked) selected.set(g.group_id, g.diagnosis_number);
    else selected.delete(g.group_id);
  });
  loadOverview();
});

// ── 再発行：選択された各案件の「既に印刷済みのシール」を取得し、まとめて印刷する ──
reissueBtn.addEventListener('click', async () => {
  const targets = Array.from(selected.entries()); // [[group_id, diagnosis_number], ...]
  if (!targets.length) return;
  if (!confirm(`${targets.length}件の診断番号について、印刷済みのシール（筐体・付属品シールを含む）をすべて再発行します。よろしいですか？`)) return;

  reissueBtn.disabled = true;
  try {
    const printTargets = [];
    for (const [groupId, dn] of targets) {
      const seals = await fetch(`/api/seal_groups/${groupId}/seals`).then(r => r.json());
      if (!seals.length) continue; // 未発行の案件には筐体・付属品も出さない
      seals.forEach(s => printTargets.push({ shindan: dn, item_type: s.item_type, no: s.number }));
      // 筐体・付属品(K)は印刷専用でDB(seals)に無いため、各案件の最後に追加する
      printTargets.push({ shindan: dn, item_type: 'K' });
    }
    if (!printTargets.length) {
      alert('印刷対象のシールがありません（まだ入庫・発行されていない可能性があります）');
      return;
    }
    await appendPrint(printTargets);
    alert(`${targets.length}件・${printTargets.length}枚のシールを再発行しました`);
    selected.clear();
    loadOverview();
  } catch (err) {
    console.error(err);
    alert('再発行に失敗しました:\n' + err.message);
  } finally {
    updateSelectionUI();
  }
});

// ── 初期ロード ──
loadOverview();
</script>
{% endblock %}
