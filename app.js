/* 첫 단골 — vanilla JS mobile web app (no external libraries)
 * Data: GenRank.com API v2 static snapshot (built by scripts/build_data.py).
 * Everything the user enters (region, move date, life types, visit notes) stays
 * in localStorage. No login, no network calls other than the static data files.
 */
(function () {
  'use strict';

  var LS_PROFILE = 'firstdangol:v1:profile';
  var STATE_PREFIX = 'firstdangol:v1:state:';
  var APP_VERSION = '1.0.0';
  var CARD_W = 1080;
  var CARD_H = 1350;

  var WEEKDAYS = ['일', '월', '화', '수', '목', '금', '토'];

  var CORE_ORDER = [
    'places-cafes', 'services-beauty-hair', 'services-fitness-gyms', 'services-fitness-yoga',
    'services-health-dental', 'services-health-oriental', 'services-pets-vets',
    'services-events-wedding', 'services-events-photography', 'services-events-florists',
    'services-home-cleaning', 'services-home-remodeling', 'services-realestate-agents',
    'services-health-dermatology', 'services-beauty-skincare', 'services-beauty-spa',
    'services-education-english', 'services-education-math', 'services-health-mental',
    'services-care-senior', 'services-care-postpartum', 'services-health-obgyn',
    'services-health-pediatrics'
  ];

  var MISSION_LABELS = {
    'places-cafes': '카페',
    'services-beauty-hair': '미용실',
    'services-fitness-gyms': '헬스장',
    'services-fitness-yoga': '요가·필라테스',
    'services-health-dental': '치과',
    'services-health-oriental': '한의원',
    'services-pets-vets': '동물병원',
    'services-events-wedding': '웨딩홀',
    'services-events-photography': '사진관',
    'services-events-florists': '꽃집',
    'services-home-cleaning': '청소',
    'services-home-remodeling': '인테리어',
    'services-realestate-agents': '부동산',
    'services-health-dermatology': '피부과',
    'services-beauty-skincare': '에스테틱',
    'services-beauty-spa': '스파·마사지',
    'services-education-english': '영어학원',
    'services-education-math': '수학학원',
    'services-health-mental': '마음 상담',
    'services-care-senior': '요양원',
    'services-care-postpartum': '산후조리원',
    'services-health-obgyn': '산부인과',
    'services-health-pediatrics': '소아과'
  };

  var MISSION_TASKS = {
    'places-cafes': '후보 중 한 곳에 가서 음료 한 잔 마셔 보기',
    'services-beauty-hair': '후보 중 한 곳에 들러 상담만 받아 봐도 좋아요',
    'services-fitness-gyms': '후보 중 한 곳에 하루 체험권이나 상담을 문의해 보기',
    'services-fitness-yoga': '후보 중 한 곳의 체험 수업에 들어가 보기',
    'services-health-dental': '후보 중 한 곳에 전화로 운영시간을 확인하고 다녀오기',
    'services-health-oriental': '후보 중 한 곳에 들러 상담을 받아 보기',
    'services-pets-vets': '후보 중 한 곳에 아이 건강검진 문의하고 들러 보기',
    'services-events-wedding': '후보 중 한 곳에 상담 예약을 잡아 보기',
    'services-events-photography': '후보 중 한 곳의 촬영 상담을 문의해 보기',
    'services-events-florists': '후보 중 한 곳에 가서 꽃 한 다발 사 보기',
    'services-home-cleaning': '후보 중 한 곳에 견적을 문의해 보기',
    'services-home-remodeling': '후보 중 한 곳에 상담을 신청해 보기',
    'services-realestate-agents': '후보 중 한 곳에 동네 시세를 물어봐도 좋아요',
    'services-health-dermatology': '후보 중 한 곳에 전화로 운영시간을 확인하고 다녀오기',
    'services-beauty-skincare': '후보 중 한 곳에 피부 상담을 받아 보기',
    'services-beauty-spa': '후보 중 한 곳에 가서 마사지 한 번 받아 보기',
    'services-education-english': '후보 중 한 곳에 레벨 테스트를 문의해 보기',
    'services-education-math': '후보 중 한 곳에 상담을 문의해 보기',
    'services-health-mental': '후보 중 한 곳에 상담 일정을 문의해 보기',
    'services-care-senior': '후보 중 한 곳에 방문 상담을 문의해 보기',
    'services-care-postpartum': '후보 중 한 곳에 이용 요금을 문의해 보기',
    'services-health-obgyn': '후보 중 한 곳에 전화로 운영시간을 확인하고 다녀오기',
    'services-health-pediatrics': '후보 중 한 곳에 전화로 운영시간을 확인하고 다녀오기'
  };

  var LIFE_TYPES = [
    { id: 'basic', label: '기본', sub: '카페·미용실·운동·건강' },
    { id: 'cleaning', label: '이사 청소·정리' },
    { id: 'pets', label: '반려동물' },
    { id: 'wedding', label: '결혼 준비' },
    { id: 'skin', label: '피부·관리' },
    { id: 'study', label: '공부' },
    { id: 'mind', label: '마음 건강' },
    { id: 'parents', label: '부모님 돌봄' },
    { id: 'baby', label: '출산 준비' }
  ];

  var TYPE_CATS = {
    cleaning: ['services-home-cleaning', 'services-home-remodeling', 'services-realestate-agents'],
    pets: ['services-pets-vets'],
    wedding: ['services-events-wedding', 'services-events-photography', 'services-events-florists'],
    skin: ['services-health-dermatology', 'services-beauty-skincare', 'services-beauty-spa'],
    study: ['services-education-english', 'services-education-math'],
    mind: ['services-health-mental'],
    parents: ['services-care-senior'],
    baby: ['services-care-postpartum', 'services-health-obgyn', 'services-health-pediatrics']
  };

  var MODEL_SHORT = {
    'openai/gpt-6-luna': 'GPT',
    'serpapi/naver-ai-overview': 'Naver 브리핑',
    'anthropic/claude-haiku-5.5': 'Claude',
    'google/gemini-3.5-flash-lite': 'Gemini',
    'serpapi/google-ai-overview': 'Google AIO',
    'serpapi/naver-ai-mode': 'Naver 탭'
  };

  var SOURCE_TYPE_KO = {
    portal: '포털', social: '소셜', community: '커뮤니티', directory: '지도·디렉터리',
    shopping: '쇼핑', media: '미디어', reference: '자료', public: '공공', other: '기타'
  };

  var ORDINAL = { 2: '두', 3: '세', 4: '네', 5: '다섯' };

  var store = {
    index: null,
    indexError: null,
    regions: {},
    regionErrors: {}
  };

  var ui = { showAllCandidates: false, currentMissionKey: null };

  // ---------------------------------------------------------------- utils
  function $(sel, root) { return (root || document).querySelector(sel); }
  function $$(sel, root) { return Array.prototype.slice.call((root || document).querySelectorAll(sel)); }

  function esc(value) {
    return String(value == null ? '' : value).replace(/[&<>"']/g, function (ch) {
      return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[ch];
    });
  }

  function pad2(n) { return String(n).padStart(2, '0'); }
  function queryParam(name) {
    try { return new URLSearchParams(location.search).get(name); } catch (e) { return null; }
  }
  var GENRANK_BASE = 'https://www.genrank.com/ko-kr';
  function genrankRegionUrl(slug) { return GENRANK_BASE + '/r/' + encodeURIComponent(slug); }
  function genrankCategoryUrl(leaf, slug) { return GENRANK_BASE + '/c/' + encodeURIComponent(leaf) + '/r/' + encodeURIComponent(slug); }
  function parseISO(iso) {
    var parts = String(iso || '').split('-').map(Number);
    return new Date(parts[0], (parts[1] || 1) - 1, parts[2] || 1);
  }
  function toISO(d) { return d.getFullYear() + '-' + pad2(d.getMonth() + 1) + '-' + pad2(d.getDate()); }
  function fmtMD(d) { return (d.getMonth() + 1) + '/' + d.getDate(); }
  function fmtFull(iso) {
    if (!iso) return '';
    var d = parseISO(iso);
    return d.getFullYear() + '.' + (d.getMonth() + 1) + '.' + d.getDate();
  }
  function addDays(d, n) { var x = new Date(d.getFullYear(), d.getMonth(), d.getDate()); x.setDate(x.getDate() + n); return x; }
  function todayLocal() { var n = new Date(); return new Date(n.getFullYear(), n.getMonth(), n.getDate()); }
  function diffDays(a, b) {
    var ua = Date.UTC(a.getFullYear(), a.getMonth(), a.getDate());
    var ub = Date.UTC(b.getFullYear(), b.getMonth(), b.getDate());
    return Math.round((ub - ua) / 86400000);
  }
  function mondayOf(d) {
    var x = new Date(d.getFullYear(), d.getMonth(), d.getDate());
    var offset = (x.getDay() + 6) % 7; // Monday = 0
    x.setDate(x.getDate() - offset);
    return x;
  }

  function weekRangeText(weekStart) {
    var s = parseISO(weekStart);
    var e = addDays(s, 6);
    return weekStart + ' (' + WEEKDAYS[s.getDay()] + ') ~ ' + pad2(e.getMonth() + 1) + '-' + pad2(e.getDate());
  }

  function isStale(index) {
    try { return diffDays(parseISO(index.meta.week_start), todayLocal()) > 14; } catch (e) { return false; }
  }

  // ---------------------------------------------------------------- storage
  function loadProfile() {
    try { return JSON.parse(localStorage.getItem(LS_PROFILE) || 'null'); } catch (e) { return null; }
  }
  function saveProfile(profile) {
    try { localStorage.setItem(LS_PROFILE, JSON.stringify(profile)); } catch (e) { /* private mode */ }
  }
  function defaultState() { return { plan: null, planSignature: null, progress: {}, seenWeek: null }; }
  function loadState(slug) {
    try {
      var raw = localStorage.getItem(STATE_PREFIX + slug);
      if (!raw) return defaultState();
      var parsed = JSON.parse(raw);
      if (!parsed || typeof parsed !== 'object') return defaultState();
      if (!parsed.progress) parsed.progress = {};
      return parsed;
    } catch (e) { return defaultState(); }
  }
  function saveState(slug, state) {
    try { localStorage.setItem(STATE_PREFIX + slug, JSON.stringify(state)); } catch (e) { /* ignore */ }
  }
  function getProgress(state, catKey) { return state.progress[catKey] || {}; }
  function updateProgress(state, catKey, patch) {
    state.progress[catKey] = Object.assign({}, state.progress[catKey] || {}, patch);
  }

  // ---------------------------------------------------------------- data
  // Fetch JSON with a 12s timeout so a stalled connection shows the error state
  // instead of spinning forever. Errors carry a `kind` for a clear Korean message.
  function fetchJson(url) {
    return new Promise(function (resolve, reject) {
      var done = false;
      var ctrl = null;
      var opts = { cache: 'no-store' };
      try { ctrl = new AbortController(); opts.signal = ctrl.signal; } catch (e) { ctrl = null; }
      var timer = setTimeout(function () {
        if (done) return;
        done = true;
        if (ctrl) { try { ctrl.abort(); } catch (e) {} }
        var err = new Error('응답 시간 초과 (12초)');
        err.kind = 'timeout';
        reject(err);
      }, 12000);
      fetch(url, opts).then(function (res) {
        if (!res.ok) {
          var httpErr = new Error('HTTP ' + res.status);
          httpErr.kind = res.status === 404 ? 'notfound' : (res.status >= 500 ? 'server' : 'http');
          httpErr.status = res.status;
          throw httpErr;
        }
        return res.json();
      }).then(function (data) {
        if (done) return;
        done = true;
        clearTimeout(timer);
        resolve(data);
      }).catch(function (err) {
        if (done) return;
        done = true;
        clearTimeout(timer);
        if (!err.kind) err.kind = (err && err.name === 'SyntaxError') ? 'parse' : 'network';
        reject(err);
      });
    });
  }

  function loadIndex(force) {
    if (store.index && !force) return Promise.resolve(store.index);
    return fetchJson('data/index.json').then(function (data) {
      store.index = data;
      store.indexError = null;
      return data;
    }).catch(function (err) {
      store.indexError = describeError(err);
      throw err;
    });
  }

  function loadRegion(slug, force) {
    if (store.regions[slug] && !force) return Promise.resolve(store.regions[slug]);
    return loadIndex().then(function (index) {
      var meta = (index.regions || []).filter(function (r) { return r.slug === slug; })[0];
      var url = meta && meta.file ? meta.file : ('data/regions/' + slug + '.json');
      return fetchJson(url);
    }).then(function (data) {
      store.regions[slug] = data;
      delete store.regionErrors[slug];
      return data;
    }).catch(function (err) {
      store.regionErrors[slug] = describeError(err);
      throw err;
    });
  }

  function describeError(err) {
    var kind = err && err.kind;
    if (kind === 'timeout') return '응답이 제때 오지 않았어요 (12초 초과). 네트워크가 느리거나 잠시 끊긴 것 같아요.';
    if (kind === 'notfound') return '이 동네·업종의 스냅샷 파일을 찾지 못했어요 (HTTP 404).';
    if (kind === 'server') return '데이터 서버가 잠시 문제가 있어요 (' + ((err && err.message) || 'HTTP 5xx') + ').';
    if (kind === 'http') return '데이터를 받지 못했어요 (' + ((err && err.message) || 'HTTP 오류') + ').';
    if (kind === 'parse') return '데이터 파일을 읽지 못했어요 (JSON 형식 오류).';
    return '인터넷 연결이 끊겼거나 데이터를 읽지 못했어요. (' + ((err && err.message) || err || 'network') + ')';
  }

  // ---------------------------------------------------------------- planning
  function missionLabel(key, regionData) {
    if (MISSION_LABELS[key]) return MISSION_LABELS[key];
    var cat = regionData && regionData.categories && regionData.categories[key];
    return (cat && cat.name_ko) || key;
  }
  function missionTask(key) {
    return MISSION_TASKS[key] || '후보 중 한 곳에 가서 상담이나 이용을 해 보기';
  }

  function planMissions(regionData, index, types) {
    var cats = regionData.categories || {};
    var available = {};
    Object.keys(cats).forEach(function (k) {
      if ((cats[k].candidates || []).length > 0) available[k] = true;
    });
    var names = index.categories || {};
    var requested = (types && types.length) ? types : ['basic'];

    // Priority after moving: cleaning first, then cafe, hair, life-type extras, fitness, health.
    var steps = [];
    if (requested.indexOf('cleaning') !== -1) steps.push({ keys: TYPE_CATS.cleaning });
    steps.push({ keys: ['places-cafes'] });
    steps.push({ keys: ['services-beauty-hair'] });
    ['pets', 'wedding', 'skin', 'study', 'mind', 'parents', 'baby'].forEach(function (t) {
      if (requested.indexOf(t) !== -1) steps.push({ keys: TYPE_CATS[t] });
    });
    steps.push({ keys: ['services-fitness-gyms', 'services-fitness-yoga'] });
    steps.push({ keys: ['services-health-dental', 'services-health-oriental'] });

    var used = {};
    var plan = [];
    var pendingSub = null;

    function push(key, subFrom) {
      used[key] = true;
      plan.push({ week: plan.length + 1, categoryKey: key, substitutedFrom: subFrom || null });
    }

    steps.forEach(function (step) {
      if (plan.length >= 4) return;
      var primary = step.keys[0];
      var primaryName = names[primary] || MISSION_LABELS[primary] || primary;
      var found = null;
      for (var i = 0; i < step.keys.length; i++) {
        var k = step.keys[i];
        if (available[k] && !used[k]) { found = k; break; }
      }
      if (found) {
        var subLabel = pendingSub || (found !== primary ? primaryName : null);
        push(found, subLabel);
        pendingSub = null;
      } else {
        pendingSub = primaryName;
      }
    });

    // Fill any remaining slots with other measured core categories in this district.
    var fallback = CORE_ORDER.filter(function (k) { return available[k] && !used[k]; });
    while (plan.length < 4 && fallback.length) {
      var key = fallback.shift();
      push(key, pendingSub);
      pendingSub = null;
    }
    return plan;
  }

  function planSignature(regionData, types) {
    var cats = regionData.categories || {};
    var keys = Object.keys(cats).filter(function (k) { return (cats[k].candidates || []).length > 0; }).sort();
    return ((types && types.length ? types : ['basic']).slice().sort().join(',')) + '||' + keys.join(',');
  }

  function ensurePlan(profile, index, regionData, state) {
    var sig = planSignature(regionData, profile.types);
    if (!state.plan || state.planSignature !== sig) {
      state.plan = planMissions(regionData, index, profile.types);
      state.planSignature = sig;
      saveState(profile.regionSlug, state);
    }
    return state.plan;
  }

  function weekStartForProfile(profile) {
    var move = parseISO(profile.moveDate || toISO(todayLocal()));
    var anchor = profile.moveBand === 'longago' ? todayLocal() : move;
    return mondayOf(anchor);
  }
  function weekRange(profile, week) {
    var s = addDays(weekStartForProfile(profile), (week - 1) * 7);
    var e = addDays(s, 6);
    return { s: s, e: e, text: fmtMD(s) + '~' + fmtMD(e), full: toISO(s) + ' ~ ' + toISO(e) };
  }
  function currentWeekNumber(profile) {
    var start = weekStartForProfile(profile);
    return Math.floor(diffDays(start, todayLocal()) / 7) + 1;
  }
  function isCurrentWeek(profile, week) {
    var cw = currentWeekNumber(profile);
    return cw >= 1 && cw <= 4 && cw === week;
  }

  function missionStatus(state, mission) {
    var p = getProgress(state, mission.categoryKey);
    if (p.visited && p.chosenSlug) return 'visited';
    if (p.skipped) return 'skipped';
    if (p.chosenSlug) return 'chosen';
    return 'todo';
  }

  // ---------------------------------------------------------------- candidate showcase
  function showcaseCandidates(candidates) {
    var pool = (candidates || []).slice().sort(function (a, b) {
      return (a.order_by_mentions || 0) - (b.order_by_mentions || 0);
    });
    var result = { top: [], rest: [] };
    if (!pool.length) return result;
    var used = {};
    function add(list, cand, badge, cls) {
      list.push({ cand: cand, badge: badge, cls: cls });
      used[cand.slug] = true;
    }
    add(result.top, pool[0], '가장 많이 불린 후보', 'badge-1');

    var rest = pool.filter(function (c) { return !used[c.slug]; });
    if (rest.length) {
      var second = rest.slice().sort(function (a, b) {
        return (b.models_mentioning - a.models_mentioning) ||
          (b.mentions - a.mentions) ||
          ((a.order_by_mentions || 0) - (b.order_by_mentions || 0));
      })[0];
      add(result.top, second, '가장 여러 AI가 꼽은 후보', 'badge-2');
    }

    rest = pool.filter(function (c) { return !used[c.slug]; });
    if (rest.length) {
      var fresh = null, hidden = null;
      for (var i = 0; i < rest.length; i++) {
        if (fresh === null && rest[i].new_this_week === true) fresh = rest[i];
        if (hidden === null && rest[i].models_mentioning === 1) hidden = rest[i];
      }
      if (fresh) add(result.top, fresh, '이번 주 새로 꼽힌 후보', 'badge-3');
      else if (hidden) add(result.top, hidden, '한 AI만 꼽은 숨은 후보', 'badge-3');
      else add(result.top, rest[0], (ORDINAL[rest[0].order_by_mentions] || rest[0].order_by_mentions) + ' 번째로 많이 불린 후보', 'badge-3');
    }

    result.rest = pool.filter(function (c) { return !used[c.slug]; }).map(function (c) {
      var label;
      if (c.new_this_week === true) label = '이번 주 새로 꼽힘';
      else if (c.models_mentioning === 1) label = '한 AI만 꼽음';
      else label = (ORDINAL[c.order_by_mentions] || c.order_by_mentions) + ' 번째로 많이 불림';
      return { cand: c, badge: label, cls: '' };
    });
    return result;
  }

  function shortModel(m) {
    return MODEL_SHORT[m.model_id] || String(m.name || '').split(' ')[0];
  }

  function sourcesLine(sources, limit) {
    var list = (sources || []).slice(0, limit || 3);
    if (!list.length) return '기록된 인용 출처가 없어요';
    return list.map(function (s) { return s.domain + '(' + s.answers + ')'; }).join(' · ') +
      ((sources || []).length > list.length ? ' …' : '');
  }

  // ---------------------------------------------------------------- chrome
  function updateChrome(index, route) {
    var metaLine = $('#metaLine');
    var profile = loadProfile();
    var m = index.meta || {};
    var stale = isStale(index);
    metaLine.innerHTML = '측정 주 ' + esc(weekRangeText(m.week_start)) +
      ' · 방법론 v' + esc(m.methodology_version) +
      ' · 출처: <a href="https://www.genrank.com/ko-kr" target="_blank" rel="noopener">GenRank.com</a>' +
      (stale ? ' <span class="stale-flag">오래된 측정 주</span>' : '');

    var brand = $('#brandLink');
    brand.setAttribute('href', profile ? '#/deck' : '#/onboarding');

    var tabbar = $('#tabbar');
    if (!profile) {
      tabbar.hidden = true;
      tabbar.innerHTML = '';
      return;
    }
    tabbar.hidden = false;
    var tab = route === '#/report' ? 'report' : 'deck';
    tabbar.innerHTML =
      '<a href="#/deck" class="' + (tab === 'deck' ? 'active' : '') + '"' + (tab === 'deck' ? ' aria-current="page"' : '') + '>' +
        '<span>4주 미션 덱</span><span class="tab-sub">매주 한 곳</span></a>' +
      '<a href="#/report" class="' + (tab === 'report' ? 'active' : '') + '"' + (tab === 'report' ? ' aria-current="page"' : '') + '>' +
        '<span>내 첫 단골</span><span class="tab-sub">방문 리포트</span></a>';
  }

  function toast(message) {
    var old = $('.toast');
    if (old) old.remove();
    var el = document.createElement('div');
    el.className = 'toast';
    el.setAttribute('role', 'status');
    el.textContent = message;
    document.body.appendChild(el);
    setTimeout(function () { if (el.parentNode) el.remove(); }, 2200);
  }

  function renderError(err) {
    var idx = store.index;
    var msg = describeError(err);
    var snapshotLine = idx && idx.meta
      ? '저장된 스냅샷: 측정 주 ' + esc(weekRangeText(idx.meta.week_start)) + ' · 방법론 v' + esc(idx.meta.methodology_version) +
        ' · 마지막 빌드 ' + esc(String(idx.meta.generated_at || '').slice(0, 10)) + '<br>'
      : '';
    $('#metaLine').textContent = '측정 주 정보를 불러오지 못했어요';
    $('#tabbar').hidden = true;
    $('#main').innerHTML =
      '<section class="state-block" role="alert">' +
        '<h1>데이터를 불러오지 못했어요</h1>' +
        '<p>' + esc(msg) + '</p>' +
        '<p class="tiny">' + snapshotLine +
          '인터넷 연결을 확인한 뒤 ‘다시 시도’를 눌러 주세요. 계속 안 되면 GenRank.com에서 원본을 직접 볼 수 있어요.</p>' +
        '<button type="button" class="btn primary" id="retryBtn">다시 시도</button>' +
        '<a class="btn ghost" href="https://www.genrank.com/ko-kr" target="_blank" rel="noopener">GenRank.com에서 원본 보기 ↗</a>' +
      '</section>';
    var btn = $('#retryBtn');
    if (btn) btn.addEventListener('click', function () { store.index = null; render(); });
  }

  // ---------------------------------------------------------------- onboarding
  function renderOnboarding(index) {
    var profile = loadProfile();
    var todayISO = toISO(todayLocal());
    var regions = (index.regions || []).slice().sort(function (a, b) {
      return String(a.name_ko).localeCompare(String(b.name_ko), 'ko');
    });
    var options = regions.map(function (r) {
      return '<option value="' + esc(r.slug) + '">' + esc(r.name_ko + ' · ' + r.parent_name_ko) + '</option>';
    }).join('');

    var requestedSlug = queryParam('region');
    var hasRequested = !!(requestedSlug && regions.some(function (r) { return r.slug === requestedSlug; }));
    var preselectedSlug = hasRequested ? requestedSlug : (profile ? profile.regionSlug : (regions[0] ? regions[0].slug : ''));
    var preselectedDate = profile ? profile.moveDate : todayISO;
    var preselectedBand = profile ? (profile.moveBand || 'today') : 'today';
    var preselectedTypes = profile && profile.types && profile.types.length ? profile.types : ['basic'];

    var typeChips = LIFE_TYPES.map(function (t) {
      var checked = preselectedTypes.indexOf(t.id) !== -1 ? ' checked' : '';
      return '<label class="chip check">' +
        '<input type="checkbox" name="lifetype" value="' + t.id + '"' + checked + '>' +
        '<span>' + esc(t.label) + (t.sub ? ' <small>' + esc(t.sub) + '</small>' : '') + '</span></label>';
    }).join('');

    var bands = [
      { id: 'today', label: '오늘' },
      { id: 'thisweek', label: '이번 주' },
      { id: 'thismonth', label: '이번 달' },
      { id: 'monthago', label: '한 달 전' },
      { id: 'longago', label: '오래됨' }
    ];
    var bandChips = bands.map(function (b) {
      return '<button type="button" class="chip" data-band="' + b.id + '" aria-pressed="' + (preselectedBand === b.id ? 'true' : 'false') + '">' + b.label + '</button>';
    }).join('');

    $('#main').innerHTML =
      '<section class="onboarding">' +
        '<div class="hero">' +
          '<p class="eyebrow">이사 온 첫 주말, 냉장고엔 물만 있고</p>' +
          '<h1 class="hero-title">동네 아는 가게가<br>하나도 없을 때</h1>' +
          '<p class="lede">AI 6곳이 이 동네에서 실제로 이름을 부른 가게를 4주 동안 매주 한 곳씩 만나 보세요. 4주 뒤엔 나만의 ‘첫 단골’ 카드가 남습니다.</p>' +
          '<p class="oneliner"><strong>한 줄로:</strong> 이사 온 동네에서 AI 6곳이 이름을 부른 가게를 4주 동안 매주 한 곳씩 만나 ‘첫 단골’을 만드는 앱이에요.</p>' +
          '<ul class="hero-points">' +
            '<li>동네·이사 날짜·생활 유형만 고르면 4주 미션 카드가 만들어져요</li>' +
            '<li>카드마다 후보 3곳과 최근 4주 언급 횟수, AI 6곳 중 몇 곳이 꼽았는지 보여 줘요</li>' +
            '<li>다녀온 곳과 한 줄 메모는 이 브라우저에만 저장돼요</li>' +
          '</ul>' +
        '</div>' +
        '<form id="onboardForm" novalidate>' +
          '<fieldset class="field">' +
            '<legend><span class="step">1</span> 어느 동네로 이사 왔나요?</legend>' +
            '<label class="sr-only" for="regionFilter">동네 이름으로 찾기</label>' +
            '<input type="search" id="regionFilter" placeholder="구 이름으로 찾기 (예: 마포)" autocomplete="off">' +
            '<label class="sr-only" for="regionSelect">동네 선택</label>' +
            '<select id="regionSelect">' + options + '</select>' +
            '<p class="hint" id="regionHint"></p>' +
          '</fieldset>' +
          '<fieldset class="field">' +
            '<legend><span class="step">2</span> 이사 온 날</legend>' +
            '<div class="chip-row" id="moveChips" role="group" aria-label="이사 날짜 빠른 선택">' + bandChips + '</div>' +
            '<label class="sr-only" for="moveDate">이사 날짜</label>' +
            '<input type="date" id="moveDate" value="' + esc(preselectedDate) + '" style="margin-top:8px">' +
            '<p class="hint" id="weekHint"></p>' +
          '</fieldset>' +
          '<fieldset class="field">' +
            '<legend><span class="step">3</span> 생활 유형 <span class="legend-sub">(선택 · 여러 개 고를 수 있어요)</span></legend>' +
            '<div class="chip-row" id="typeChips">' + typeChips + '</div>' +
          '</fieldset>' +
          '<p class="form-error" id="formError" role="alert" hidden></p>' +
          '<button type="submit" class="btn primary big">4주 미션 카드 만들기</button>' +
          '<p class="privacy-note">입력한 내용은 이 브라우저(localStorage)에만 저장돼요.<br>로그인도, 서버 전송도 없습니다.</p>' +
        '</form>' +
      '</section>';

    if (preselectedSlug) {
      var sel = $('#regionSelect');
      if (sel) sel.value = preselectedSlug;
    }

    var regionSelect = $('#regionSelect');
    var regionFilter = $('#regionFilter');
    var regionHint = $('#regionHint');
    var moveDateInput = $('#moveDate');
    var moveChips = $('#moveChips');
    var weekHint = $('#weekHint');
    var allOptions = regions.map(function (r) {
      return { value: r.slug, text: r.name_ko + ' · ' + r.parent_name_ko, name: r.name_ko, meta: r };
    });
    var band = preselectedBand;

    function updateRegionHint() {
      var found = regions.filter(function (r) { return r.slug === regionSelect.value; })[0];
      if (!found) { regionHint.textContent = '동네를 선택해 주세요.'; return; }
      var count = (found.available || []).length;
      var text = '선택한 동네: ' + found.full_name + ' · 측정된 미션 업종 ' + count + '개';
      if (count < 4) text += ' (아직 적게 측정돼 미션이 줄어들 수 있어요)';
      regionHint.textContent = text;
    }

    function updateWeekHint() {
      if (!moveDateInput.value) { weekHint.textContent = ''; return; }
      var temp = { moveDate: moveDateInput.value, moveBand: band };
      var r1 = weekRange(temp, 1);
      var cw = currentWeekNumber(temp);
      var tail;
      if (band === 'longago') tail = '오래 사신 동네라면 오늘부터 1주차로 시작해요.';
      else if (cw < 1) tail = '아직 1주차 전이에요.';
      else if (cw > 4) tail = '4주 미션 기간이 지났어요 — 원하는 주차부터 이어서 해도 좋아요.';
      else tail = '오늘은 ' + cw + '주차예요.';
      weekHint.textContent = '1주차 · ' + r1.text + ' 시작 · ' + tail;
    }

    regionFilter.addEventListener('input', function () {
      var q = regionFilter.value.trim().toLowerCase();
      var current = regionSelect.value;
      var list = allOptions.filter(function (o) {
        return !q || o.text.toLowerCase().indexOf(q) !== -1 || o.value.indexOf(q) !== -1;
      });
      regionSelect.innerHTML = '';
      if (!list.length) {
        var empty = document.createElement('option');
        empty.value = '';
        empty.textContent = '검색 결과가 없어요';
        regionSelect.appendChild(empty);
      } else {
        list.forEach(function (o) {
          var opt = document.createElement('option');
          opt.value = o.value;
          opt.textContent = o.text;
          regionSelect.appendChild(opt);
        });
        var keep = list.filter(function (o) { return o.value === current; })[0];
        regionSelect.value = keep ? current : list[0].value;
      }
      updateRegionHint();
    });
    regionSelect.addEventListener('change', updateRegionHint);

    moveChips.addEventListener('click', function (ev) {
      var btn = ev.target.closest('button[data-band]');
      if (!btn) return;
      band = btn.getAttribute('data-band');
      $$('button[data-band]', moveChips).forEach(function (b) {
        b.setAttribute('aria-pressed', String(b.getAttribute('data-band') === band));
      });
      var today = todayLocal();
      if (band === 'today' || band === 'thisweek' || band === 'longago') moveDateInput.value = toISO(today);
      else if (band === 'thismonth') moveDateInput.value = toISO(new Date(today.getFullYear(), today.getMonth(), 1));
      else if (band === 'monthago') moveDateInput.value = toISO(addDays(today, -30));
      updateWeekHint();
    });
    moveDateInput.addEventListener('change', function () {
      band = 'custom';
      $$('button[data-band]', moveChips).forEach(function (b) { b.setAttribute('aria-pressed', 'false'); });
      updateWeekHint();
    });

    updateRegionHint();
    updateWeekHint();

    $('#onboardForm').addEventListener('submit', function (ev) {
      ev.preventDefault();
      var errBox = $('#formError');
      var slug = regionSelect.value;
      if (!slug) {
        errBox.textContent = '동네를 하나 골라 주세요.';
        errBox.hidden = false;
        return;
      }
      if (!moveDateInput.value) {
        errBox.textContent = '이사 온 날을 골라 주세요.';
        errBox.hidden = false;
        return;
      }
      errBox.hidden = true;
      var types = $$('input[name="lifetype"]:checked').map(function (inp) { return inp.value; });
      if (!types.length) types = ['basic'];
      var previous = loadProfile();
      var nextProfile = {
        regionSlug: slug,
        moveDate: moveDateInput.value,
        moveBand: band,
        types: types,
        createdAt: (previous && previous.createdAt) || new Date().toISOString(),
        lastSeenWeek: (previous && previous.regionSlug === slug && previous.lastSeenWeek) ? previous.lastSeenWeek : index.meta.week_start,
        appVersion: APP_VERSION
      };
      saveProfile(nextProfile);
      // Drop a ?region=... prefill from the URL so later visits keep the saved profile's district.
      try {
        history.replaceState(null, '', location.pathname + '#/deck');
        render();
      } catch (e) {
        location.hash = '#/deck';
      }
    });
  }

  // ---------------------------------------------------------------- deck
  function deckCardHtml(profile, state, regionData, mission) {
    var cat = regionData.categories[mission.categoryKey] || { candidates: [], name_ko: mission.categoryKey };
    var label = missionLabel(mission.categoryKey, regionData);
    var status = missionStatus(state, mission);
    var p = getProgress(state, mission.categoryKey);
    var range = weekRange(profile, mission.week);
    var current = isCurrentWeek(profile, mission.week);
    var count = (cat.candidates || []).length;

    var statusLine;
    if (status === 'visited') statusLine = '다녀왔어요 · ' + (p.chosenName || '');
    else if (status === 'chosen') statusLine = '이번 주 갈 곳: ' + (p.chosenName || '');
    else if (status === 'skipped') statusLine = '이번 주는 건너뜀';
    else statusLine = count ? ('후보 ' + count + '곳 · 아직 안 골랐어요') : '후보 없음';

    var regionSlugForLink = (regionData.region && regionData.region.slug) || profile.regionSlug;
    var grCatUrl = genrankCategoryUrl(mission.categoryKey, regionSlugForLink);
    var grCatLabel = (regionData.region ? regionData.region.name_ko + ' ' : '') + label;

    return '<li class="mission-card status-' + status + (current ? ' is-current' : '') + '">' +
      '<a class="mission-link" href="#/m/' + mission.week + '">' +
        '<div class="mission-head">' +
          '<span class="week-pill">' + mission.week + '주차' + (current ? ' · 이번 주' : '') + '</span>' +
          '<span class="week-dates">' + esc(range.text) + '</span>' +
        '</div>' +
        '<h2 class="mission-title">동네 첫 ' + esc(label) + ' 단골 만들기</h2>' +
        '<p class="mission-task">' + esc(missionTask(mission.categoryKey)) + '</p>' +
        '<p class="mission-status"><span class="status-dot" aria-hidden="true"></span>' + esc(statusLine) + '</p>' +
        (mission.substitutedFrom ? '<p class="sub-note">이 동네는 아직 ‘' + esc(mission.substitutedFrom) + '’ 업종을 측정하지 않아 다음 미션으로 바꿨어요.</p>' : '') +
      '</a>' +
      '<p class="card-glinks"><a class="genrank-link small" href="' + esc(grCatUrl) + '" target="_blank" rel="noopener">GenRank.com ' + esc(grCatLabel) + ' 페이지 보기 ↗</a></p>' +
    '</li>';
  }

  function renderDeck(index, profile) {
    var regionMeta = (index.regions || []).filter(function (r) { return r.slug === profile.regionSlug; })[0];
    if (!regionMeta) {
      $('#main').innerHTML =
        '<section class="state-block"><h1>저장된 동네 정보를 찾을 수 없어요</h1>' +
        '<p>동네 설정을 다시 해 주세요.</p>' +
        '<a class="btn primary" href="#/onboarding">동네 다시 고르기</a></section>';
      return Promise.resolve();
    }
    return loadRegion(profile.regionSlug).then(function (regionData) {
      var state = loadState(profile.regionSlug);
      var missions = ensurePlan(profile, index, regionData, state);
      var weekStart = index.meta.week_start;
      var newWeek = !!(profile.lastSeenWeek && profile.lastSeenWeek !== weekStart);
      var visitedCount = missions.filter(function (m) { return missionStatus(state, m) === 'visited'; }).length;
      var stale = isStale(index);
      var regionPageUrl = genrankRegionUrl(profile.regionSlug);

      if (!missions.length) {
        $('#main').innerHTML =
          '<section class="state-block" role="status">' +
            '<h1>이 동네는 아직 측정된 미션이 없어요</h1>' +
            '<p>' + esc(regionData.region.full_name) + '의 핵심 업종 스냅샷이 비어 있어요. 다른 동네를 고르거나 GenRank.com에서 원본을 확인해 보세요.</p>' +
            '<a class="btn primary" href="#/onboarding">다른 동네 고르기</a>' +
            '<a class="btn ghost" href="' + esc(regionPageUrl) + '" target="_blank" rel="noopener">GenRank.com에서 ' + esc(regionData.region.name_ko) + ' 지역 페이지 보기 ↗</a>' +
          '</section>';
        return;
      }

      var cards = missions.map(function (m) { return deckCardHtml(profile, state, regionData, m); }).join('');
      var dots = missions.map(function (m) {
        var st = missionStatus(state, m);
        return '<i class="' + (st === 'visited' ? 'done' : (st === 'chosen' ? 'chosen' : '')) + '"></i>';
      }).join('');

      var regionCatCount = regionMeta.available ? regionMeta.available.length : Object.keys(regionData.categories || {}).length;
      var coverageNote = '';
      if (missions.length < 4) {
        coverageNote = '<p class="coverage-note">이 동네는 측정된 핵심 업종이 ' + regionCatCount +
          '개라 미션이 ' + missions.length + '주차까지예요. 업종이 늘면 카드가 채워져요.</p>';
      } else if (regionCatCount < 8) {
        coverageNote = '<p class="coverage-note">이 동네는 측정된 핵심 업종이 ' + regionCatCount +
          '개예요. 생활 유형을 바꾸면 그중에서 미션이 만들어져요.</p>';
      }

      $('#main').innerHTML =
        '<section class="deck">' +
          (newWeek ? '<div class="banner new-week" role="status"><strong>새 측정 주 ' + esc(weekStart) + '</strong> 스냅샷으로 카드가 갱신됐어요.' +
            (index.meta.previous_week ? ' (지난 측정 주 ' + esc(index.meta.previous_week) + ' → ' + esc(weekStart) + ')' : '') + '</div>' : '') +
          (stale ? '<div class="banner warn">오래된 측정 주예요. ' + esc(weekStart) + ' 측정 기준입니다.</div>' : '') +
          '<div class="region-head">' +
            '<p class="eyebrow">' + esc(regionData.region.full_name) + ' · 이사 온 날 ' + esc(fmtFull(profile.moveDate)) + '</p>' +
            '<h1>내 4주 미션 덱</h1>' +
            '<p class="lede">카드 한 장을 열어 후보 3곳 중 한 곳을 고르고, 다녀와서 한 줄 메모를 남겨 보세요.</p>' +
            '<p class="refresh-note">측정 주 ' + esc(weekStart) + ' · 지난 측정 주 ' + esc(index.meta.previous_week || '') + ' → 이번 주' +
              ' · 매주 월요일 새 측정 주로 자동 갱신<span class="new-week-pill">자동 갱신</span></p>' +
            '<div class="genrank-links">' +
              '<a class="genrank-link" href="' + esc(regionPageUrl) + '" target="_blank" rel="noopener">GenRank.com에서 ' + esc(regionData.region.name_ko) + ' 지역 페이지 보기 ↗</a>' +
              '<a class="genrank-link subtle" href="r/' + esc(profile.regionSlug) + '/">' + esc(regionData.region.name_ko) + ' 정적 페이지 보기 (검색·공유용) →</a>' +
            '</div>' +
          '</div>' +
          '<div class="progress-strip" aria-label="방문 진행 상황">' +
            '<span class="progress-count">첫 단골 <strong>' + visitedCount + '</strong> / ' + missions.length + '</span>' +
            '<span class="progress-dots" aria-hidden="true">' + dots + '</span>' +
          '</div>' +
          '<ol class="deck-list">' + cards + '</ol>' +
          coverageNote +
          '<div class="deck-actions">' +
            '<a class="btn secondary" href="#/report">내 첫 단골 리포트 보기</a>' +
            '<button type="button" class="btn ghost" id="resetProfile">동네·이사 날짜 다시 설정</button>' +
          '</div>' +
          '<details class="how">' +
            '<summary>미션 카드는 어떻게 만들어졌나요?</summary>' +
            '<ul>' +
              '<li>측정 주 ' + esc(weekStart) + ' · 방법론 v' + esc(index.meta.methodology_version) + ' · 출처 GenRank.com</li>' +
              '<li>GenRank 지역 질문 결과의 최근 4주 counts를 그대로 씁니다.</li>' +
              '<li>현재 AI 패널 ' + (index.meta.panel || []).length + '곳의 답변만 세고, 같은 업체가 나온 답변 수와 언급 횟수만 보여 줘요.</li>' +
              '<li>점수나 품질 순위를 새로 계산하지 않아요. 업체 품질·판매 순위가 아닙니다.</li>' +
              '<li>이사 날짜 기준으로 1주차(월~일)를 잡고, 생활 유형에 맞는 업종을 급한 순서(청소·정리 → 카페 → 미용실 → 몸·건강)로 4장 골라요.</li>' +
              '<li>새 측정 주 갱신: 매주 월요일 09:00(한국 시간)에 GitHub Actions가 새 스냅샷을 다시 빌드해 data/와 정적 페이지를 갱신합니다(응답은 data/에 저장, 앱 실행 중 API 호출 0회). 이 기기의 마지막 확인 측정 주(' + esc(profile.lastSeenWeek || '') + ')와 새 측정 주가 다르면 위에 ‘새 측정 주’ 배너가 뜹니다.</li>' +
            '</ul>' +
          '</details>' +
        '</section>';

      var resetBtn = $('#resetProfile');
      if (resetBtn) resetBtn.addEventListener('click', function () { location.hash = '#/onboarding'; });

      // Mark the new week as seen after the banner is rendered once.
      if (newWeek) {
        profile.lastSeenWeek = weekStart;
        saveProfile(profile);
      }
    });
  }

  // ---------------------------------------------------------------- mission detail
  function candidateHtml(cand, badge, badgeCls, ctx) {
    var isChosen = ctx.chosenSlug === cand.slug;
    var isVisited = isChosen && ctx.p.visited;
    var dots = (cand.by_model || []).map(function (m) {
      var on = m.mentions > 0;
      var label = m.name + ': ' + m.trials + '번 중 ' + m.mentions + '번 언급';
      return '<li class="' + (on ? 'on' : '') + '" title="' + esc(label) + '" aria-label="' + esc(label) + '">' +
        '<span class="dot" aria-hidden="true"></span>' + esc(shortModel(m)) + '</li>';
    }).join('');

    var visitedBox = '';
    if (isVisited) {
      var revisitLabel = ctx.p.revisit === 'again' ? '또 갈래요' : (ctx.p.revisit === 'once' ? '한 번은 됐어요' : '');
      visitedBox =
        '<div class="visited-box">' +
          '<p class="v-line">✓ 다녀왔어요' + (revisitLabel ? ' · ' + esc(revisitLabel) : '') + '</p>' +
          (ctx.p.memo ? '<p class="v-memo">“' + esc(ctx.p.memo) + '”</p>' : '') +
          '<p class="v-meta">' + esc(ctx.p.visitedAt || '') + ' 기록 · 이 브라우저에만 저장됨</p>' +
          '<button type="button" class="btn ghost small" data-open-visit="' + esc(cand.slug) + '">방문 기록 고치기</button>' +
        '</div>';
    }

    var action;
    if (!isChosen) {
      action = '<button type="button" class="btn choose" data-choose="' + esc(cand.slug) + '">이번 주 이 곳으로 정하기</button>';
    } else if (!isVisited) {
      action = '<button type="button" class="btn primary" data-open-visit="' + esc(cand.slug) + '">다녀왔어요!</button>';
    } else {
      action = '';
    }

    return '<article class="cand' + (isChosen ? ' is-chosen' : '') + '" data-slug="' + esc(cand.slug) + '">' +
      '<div class="cand-head">' +
        '<span class="badge ' + badgeCls + '">' + esc(badge) + '</span>' +
        (isChosen ? '<span class="chosen-tag">' + (ctx.p.visited ? '첫 단골' : '이번 주 갈 곳') + '</span>' : '') +
      '</div>' +
      '<h3 class="cand-name">' + esc(cand.name) + '</h3>' +
      '<p class="count-main">최근 4주 ' + esc(cand.trials) + '개 AI 답변 중 <strong>' + esc(cand.mentions) + '번 언급</strong></p>' +
      '<p class="count-sub">AI ' + ctx.panelSize + '곳 중 <strong>' + esc(cand.models_mentioning) + '곳</strong>이 꼽음</p>' +
      '<ul class="model-dots" aria-label="AI 서비스별 언급: ' + ctx.panelSize + '곳 중 ' + esc(cand.models_mentioning) + '곳">' + dots + '</ul>' +
      '<p class="cite-line">AI가 이 질문을 답할 때 참고한 출처: ' + esc(sourcesLine(ctx.citedSources, 3)) + '</p>' +
      '<a class="g-link" href="' + esc(cand.public_url) + '" target="_blank" rel="noopener">GenRank.com에서 이 업체 보기 ↗</a>' +
      visitedBox +
      (action ? '<div class="cand-actions">' + action + '</div>' : '') +
    '</article>';
  }

  function renderMission(index, profile, week) {
    return loadRegion(profile.regionSlug).then(function (regionData) {
      var state = loadState(profile.regionSlug);
      var missions = ensurePlan(profile, index, regionData, state);
      var mission = missions.filter(function (m) { return m.week === week; })[0];
      if (!mission) {
        $('#main').innerHTML =
          '<section class="state-block"><h1>이번 주차 미션을 찾을 수 없어요</h1>' +
          '<p>미션 덱으로 돌아가 카드를 다시 골라 주세요.</p>' +
          '<a class="btn primary" href="#/deck">미션 덱으로</a></section>';
        return;
      }
      if (ui.currentMissionKey !== profile.regionSlug + ':' + week) {
        ui.currentMissionKey = profile.regionSlug + ':' + week;
        ui.showAllCandidates = false;
      }

      var cat = regionData.categories[mission.categoryKey];
      if (!cat) {
        $('#main').innerHTML =
          '<section class="state-block"><h1>이 업종 데이터를 찾을 수 없어요</h1>' +
          '<p>스냅샷에 이 업종이 없어요. 미션 덱으로 돌아가 주세요.</p>' +
          '<a class="btn primary" href="#/deck">미션 덱으로</a></section>';
        return;
      }

      var p = getProgress(state, mission.categoryKey) || {};
      var status = missionStatus(state, mission);
      var label = missionLabel(mission.categoryKey, regionData);
      var range = weekRange(profile, mission.week);
      var current = isCurrentWeek(profile, mission.week);
      var showcase = showcaseCandidates(cat.candidates || []);
      var shown = ui.showAllCandidates ? showcase.top.concat(showcase.rest) : showcase.top;

      var ctx = {
        p: p,
        chosenSlug: p.chosenSlug || null,
        panelSize: (index.meta.panel || []).length,
        citedSources: cat.cited_sources || []
      };

      var candHtml = shown.map(function (entry) {
        return candidateHtml(entry.cand, entry.badge, entry.cls, ctx);
      }).join('');

      var sourcesHtml = (cat.cited_sources || []).map(function (s) {
        return '<li><span class="src-domain">' + esc(s.domain) + '</span>' +
          '<span class="src-count">' + esc(s.answers) + '회 인용</span>' +
          '<span class="src-type">' + esc(SOURCE_TYPE_KO[s.type] || s.type || '기타') + '</span></li>';
      }).join('');
      if (!sourcesHtml) sourcesHtml = '<li><span class="src-domain">이번 주 기록된 인용 출처가 없어요</span></li>';

      var raw = {
        week_start: cat.week_start,
        methodology_version: index.meta.methodology_version,
        question: cat.question,
        window: cat.window,
        trials_total: cat.trials_total,
        entity_count: cat.entity_count,
        candidates: (cat.candidates || []).map(function (c) {
          return {
            name: c.name, slug: c.slug, trials: c.trials, mentions: c.mentions,
            models_mentioning: c.models_mentioning, new_this_week: c.new_this_week,
            by_model: (c.by_model || []).map(function (m) {
              return { model_id: m.model_id, trials: m.trials, mentions: m.mentions, mean_rank: m.mean_rank };
            })
          };
        })
      };

      var skipLabel = p.skipped ? '건너뛰기 취소' : '이번 주는 건너뛰기';
      var regionSlug = profile.regionSlug;
      var categoryPage = genrankCategoryUrl(mission.categoryKey, regionSlug);
      var regionPageUrl = genrankRegionUrl(regionSlug);

      $('#main').innerHTML =
        '<section class="mission">' +
          '<a class="back-link" href="#/deck">← 미션 덱</a>' +
          '<header class="mission-header">' +
            '<p class="eyebrow">' + mission.week + '주차 · ' + esc(range.text) + (current ? ' · 이번 주' : '') + '</p>' +
            '<h1>동네 첫 ' + esc(label) + ' 단골 만들기</h1>' +
            '<p class="lede">' + esc(missionTask(mission.categoryKey)) + '</p>' +
            (mission.substitutedFrom ? '<p class="notice-sub">이 동네는 아직 ‘' + esc(mission.substitutedFrom) + '’ 업종을 측정하지 않아 다음 미션으로 바꿨어요.</p>' : '') +
          '</header>' +

          '<div class="question-box">' +
            '<p class="eyebrow">GenRank 지역 질문</p>' +
            '<p class="question-text">“' + esc(cat.question.text) + '”</p>' +
            '<p class="question-sub">최근 4주 ' + esc((cat.window && cat.window.from_week) || '') + ' ~ ' + esc((cat.window && cat.window.to_week) || cat.week_start) +
              ' · 이 질문에 이름이 나온 ' + esc(cat.entity_count) + '곳 중 언급 많은 후보 ' + (cat.candidates || []).length + '곳</p>' +
          '</div>' +

          '<div class="genrank-links" aria-label="GenRank.com 원본 페이지">' +
            '<a class="genrank-link" href="' + esc(categoryPage) + '" target="_blank" rel="noopener">GenRank.com에서 “' + esc(cat.question.text) + '” 질문·' + esc(cat.name_ko || label) + ' 지역 페이지 보기 ↗</a>' +
            '<a class="genrank-link subtle" href="' + esc(regionPageUrl) + '" target="_blank" rel="noopener">GenRank.com에서 ' + esc(regionData.region.name_ko) + ' 지역 페이지 보기 ↗</a>' +
            '<a class="genrank-link subtle" href="r/' + esc(regionSlug) + '/">' + esc(regionData.region.name_ko) + ' 정적 페이지 보기 (검색·공유용) →</a>' +
          '</div>' +

          '<details class="sources">' +
            '<summary>AI가 이 질문을 답할 때 참고한 출처 <span class="summary-sub">' + (cat.cited_sources || []).length + '개 도메인</span></summary>' +
            '<ul class="source-list">' + sourcesHtml + '</ul>' +
            '<p class="tiny">이번 주 AI ' + ctx.panelSize + '곳 답변에 인용된 URL을 도메인별로 센 횟수예요. 원문은 GenRank.com에서 볼 수 있어요.</p>' +
          '</details>' +

          (shown.length
            ? '<h2 class="section-label">이번 주 후보 ' + shown.length + '곳</h2>' +
              '<div class="cand-list">' + candHtml + '</div>'
            : '<div class="empty-state" role="status">' +
                '<p class="empty-title">이 업종은 아직 후보가 없어요</p>' +
                '<p>' + esc(regionData.region.name_ko) + '에서 ‘' + esc(cat.name_ko || label) + '’ 질문에 AI 답변에서 이름이 나온 후보가 아직 없어요. 다른 미션을 열어 보거나 GenRank.com에서 원본을 확인해 보세요.</p>' +
                '<a class="btn secondary" href="' + esc(categoryPage) + '" target="_blank" rel="noopener">GenRank.com에서 이 업종·지역 페이지 보기 ↗</a>' +
                '<a class="btn ghost" href="#/deck">미션 덱으로 돌아가기</a>' +
              '</div>') +

          '<div class="mission-actions">' +
            (showcase.rest.length ? '<button type="button" class="btn ghost" id="toggleMore">' + (ui.showAllCandidates ? '후보 3곳만 보기' : '다른 후보 보기 (' + showcase.rest.length + '곳 더)') + '</button>' : '') +
            '<button type="button" class="btn ghost" id="skipBtn">' + skipLabel + '</button>' +
          '</div>' +
          (p.skipped ? '<p class="hint">이번 주는 건너뛰었어요. 마음이 바뀌면 후보를 골라도 괜찮아요.</p>' : '') +

          '<details class="raw">' +
            '<summary>화면 수치의 API 원시값 보기</summary>' +
            '<pre>' + esc(JSON.stringify(raw, null, 1)) + '</pre>' +
          '</details>' +
          '<p class="tiny">이 카드의 모든 수치는 GenRank API v2 응답에서 그대로 가져왔어요. 측정 주 ' + esc(index.meta.week_start) +
            ' · 방법론 v' + esc(index.meta.methodology_version) + ' · 출처: <a href="' + esc(categoryPage) + '" target="_blank" rel="noopener">GenRank.com에서 이 동네·업종 페이지 보기</a></p>' +
        '</section>';

      // ---- events
      $$('[data-choose]', $('#main')).forEach(function (btn) {
        btn.addEventListener('click', function () {
          var slug = btn.getAttribute('data-choose');
          var cand = (cat.candidates || []).filter(function (c) { return c.slug === slug; })[0];
          if (!cand) return;
          var st = loadState(profile.regionSlug);
          var prev = getProgress(st, mission.categoryKey);
          var sameChoice = prev.chosenSlug === slug;
          var patch = { chosenSlug: slug, chosenName: cand.name, skipped: false };
          if (!sameChoice && prev.visited) {
            patch.visited = false; patch.memo = ''; patch.revisit = null; patch.visitedAt = null;
          }
          updateProgress(st, mission.categoryKey, patch);
          saveState(profile.regionSlug, st);
          rerenderKeepScroll();
        });
      });

      $$('[data-open-visit]', $('#main')).forEach(function (btn) {
        btn.addEventListener('click', function () {
          var slug = btn.getAttribute('data-open-visit');
          var cand = (cat.candidates || []).filter(function (c) { return c.slug === slug; })[0];
          if (!cand) return;
          openVisitSheet(profile, mission, cat, cand, getProgress(loadState(profile.regionSlug), mission.categoryKey));
        });
      });

      var toggleMore = $('#toggleMore');
      if (toggleMore) {
        toggleMore.addEventListener('click', function () {
          ui.showAllCandidates = !ui.showAllCandidates;
          rerenderKeepScroll();
        });
      }

      var skipBtn = $('#skipBtn');
      if (skipBtn) {
        skipBtn.addEventListener('click', function () {
          var st = loadState(profile.regionSlug);
          var prev = getProgress(st, mission.categoryKey);
          updateProgress(st, mission.categoryKey, { skipped: !prev.skipped });
          saveState(profile.regionSlug, st);
          rerenderKeepScroll();
        });
      }
    });
  }

  // ---------------------------------------------------------------- visit sheet
  function closeSheet() {
    var root = $('#sheetRoot');
    root.hidden = true;
    root.innerHTML = '';
  }

  function openVisitSheet(profile, mission, cat, cand, p) {
    var root = $('#sheetRoot');
    var revisit = p.revisit || null;
    var catLabel = missionLabel(mission.categoryKey, { categories: {} });
    root.hidden = false;
    root.innerHTML =
      '<div class="sheet-backdrop" data-sheet-close></div>' +
      '<section class="sheet" role="dialog" aria-modal="true" aria-labelledby="sheetTitle">' +
        '<h2 id="sheetTitle">' + esc(cand.name) + '에 다녀왔어요!</h2>' +
        '<p class="sheet-sub">' + mission.week + '주차 · ' + esc(catLabel) + ' 미션</p>' +
        '<label class="field-label" for="memoInput">한 줄 메모 (선택)</label>' +
        '<input id="memoInput" type="text" maxlength="80" placeholder="예: 라떼가 고소해요" value="' + esc(p.memo || '') + '">' +
        '<p class="field-label">어땠나요? (선택)</p>' +
        '<div class="choice-row" role="group" aria-label="재방문 의사">' +
          '<button type="button" class="choice" data-revisit="again" aria-pressed="' + (revisit === 'again' ? 'true' : 'false') + '">또 갈래요</button>' +
          '<button type="button" class="choice" data-revisit="once" aria-pressed="' + (revisit === 'once' ? 'true' : 'false') + '">한 번은 됐어요</button>' +
        '</div>' +
        '<p class="tiny">메모는 이 브라우저에만 저장돼요. 개인정보는 적지 마세요.</p>' +
        '<div class="sheet-actions">' +
          '<button type="button" class="btn primary" id="saveVisit">기록 저장</button>' +
          '<button type="button" class="btn ghost" data-sheet-close>취소</button>' +
        '</div>' +
      '</section>';

    $$('.choice', root).forEach(function (btn) {
      btn.addEventListener('click', function () {
        var v = btn.getAttribute('data-revisit');
        revisit = (revisit === v) ? null : v;
        $$('.choice', root).forEach(function (b) {
          b.setAttribute('aria-pressed', String(b.getAttribute('data-revisit') === revisit));
        });
      });
    });

    $$('[data-sheet-close]', root).forEach(function (el) {
      el.addEventListener('click', closeSheet);
    });

    var memoInput = $('#memoInput', root);
    if (memoInput) memoInput.focus();

    $('#saveVisit', root).addEventListener('click', function () {
      var memo = (memoInput.value || '').trim().slice(0, 80);
      var st = loadState(profile.regionSlug);
      updateProgress(st, mission.categoryKey, {
        chosenSlug: cand.slug,
        chosenName: cand.name,
        skipped: false,
        visited: true,
        memo: memo,
        revisit: revisit,
        visitedAt: toISO(todayLocal())
      });
      saveState(profile.regionSlug, st);
      closeSheet();
      toast('방문 기록을 저장했어요');
      rerenderKeepScroll();
    });
  }

  // ---------------------------------------------------------------- report card canvas
  function roundRect(ctx, x, y, w, h, r) {
    ctx.beginPath();
    if (ctx.roundRect) { ctx.roundRect(x, y, w, h, r); return; }
    ctx.moveTo(x + r, y);
    ctx.arcTo(x + w, y, x + w, y + h, r);
    ctx.arcTo(x + w, y + h, x, y + h, r);
    ctx.arcTo(x, y + h, x, y, r);
    ctx.arcTo(x, y, x + w, y, r);
    ctx.closePath();
  }

  function fitText(ctx, text, maxWidth) {
    var str = String(text || '');
    if (ctx.measureText(str).width <= maxWidth) return str;
    var ell = '…';
    while (str.length > 1 && ctx.measureText(str + ell).width > maxWidth) {
      str = str.slice(0, -1);
    }
    return str + ell;
  }

  function roundRectPath(ctx, x, y, w, h, r) { roundRect(ctx, x, y, w, h, r); }

  function drawReportCard(data, scale) {
    var canvas = document.createElement('canvas');
    var s = scale || 1;
    canvas.width = Math.round(CARD_W * s);
    canvas.height = Math.round(CARD_H * s);
    var ctx = canvas.getContext('2d');
    ctx.scale(s, s);

    var FONT = "'Pretendard','Apple SD Gothic Neo','Noto Sans KR','Noto Sans CJK KR','Malgun Gothic',sans-serif";

    // background
    var grad = ctx.createLinearGradient(0, 0, CARD_W, CARD_H);
    grad.addColorStop(0, '#FFF9F0');
    grad.addColorStop(0.6, '#FBEFDD');
    grad.addColorStop(1, '#F3E0C6');
    ctx.fillStyle = grad;
    ctx.fillRect(0, 0, CARD_W, CARD_H);

    // soft decoration
    ctx.fillStyle = 'rgba(31,94,71,0.07)';
    ctx.beginPath(); ctx.arc(970, 100, 240, 0, Math.PI * 2); ctx.fill();
    ctx.fillStyle = 'rgba(217,108,59,0.08)';
    ctx.beginPath(); ctx.arc(70, 1300, 210, 0, Math.PI * 2); ctx.fill();

    ctx.strokeStyle = 'rgba(31,94,71,0.22)';
    ctx.lineWidth = 3;
    roundRectPath(ctx, 40, 40, CARD_W - 80, CARD_H - 80, 36);
    ctx.stroke();

    var padX = 96;
    var y = 148;

    // top pill "첫 단골"
    ctx.textBaseline = 'middle';
    ctx.font = '800 34px ' + FONT;
    var pillText = '첫 단골';
    var pillW = ctx.measureText(pillText).width + 60;
    ctx.fillStyle = '#1F5E47';
    roundRectPath(ctx, padX, y - 34, pillW, 68, 34);
    ctx.fill();
    ctx.fillStyle = '#FFF9F0';
    ctx.textAlign = 'left';
    ctx.fillText(pillText, padX + 30, y + 2);

    ctx.textAlign = 'right';
    ctx.font = '600 30px ' + FONT;
    ctx.fillStyle = '#5B6962';
    ctx.fillText(data.weekRange, CARD_W - padX, y + 2);
    ctx.textAlign = 'left';

    // headings
    y = 282;
    ctx.textBaseline = 'alphabetic';
    ctx.fillStyle = '#5B6962';
    ctx.font = '600 36px ' + FONT;
    ctx.fillText(fitText(ctx, data.regionName + ' · 4주 정착', CARD_W - padX * 2), padX, y);

    y = 384;
    ctx.fillStyle = '#1E2A24';
    ctx.font = '800 88px ' + FONT;
    ctx.fillText('첫 단골 ' + data.count + '곳', padX, y);

    y = 456;
    ctx.fillStyle = '#6B5A47';
    ctx.font = '500 34px ' + FONT;
    ctx.fillText('이사 온 동네에서 만난, 나의 첫 단골들', padX, y);

    // divider
    y = 505;
    ctx.strokeStyle = 'rgba(30,42,36,0.16)';
    ctx.lineWidth = 2;
    ctx.beginPath(); ctx.moveTo(padX, y); ctx.lineTo(CARD_W - padX, y); ctx.stroke();

    // visited items (max 4)
    var items = (data.visited || []).slice(0, 4);
    var startY = 586;
    var step = 136;
    items.forEach(function (item, idx) {
      var cy = startY + idx * step;

      ctx.fillStyle = '#D96C3B';
      ctx.beginPath(); ctx.arc(padX + 32, cy - 12, 32, 0, Math.PI * 2); ctx.fill();
      ctx.fillStyle = '#FFFFFF';
      ctx.font = '800 33px ' + FONT;
      ctx.textAlign = 'center';
      ctx.textBaseline = 'middle';
      ctx.fillText(String(idx + 1), padX + 32, cy - 10);
      ctx.textAlign = 'left';

      // revisit pill on the right
      var rightLimit = CARD_W - padX;
      if (item.revisit) {
        var revText = item.revisit === 'again' ? '또 갈래요' : '한 번은 됐어요';
        ctx.font = '700 25px ' + FONT;
        var revW = ctx.measureText(revText).width + 40;
        var revX = rightLimit - revW;
        ctx.fillStyle = item.revisit === 'again' ? '#DCEFE4' : '#F1E8D9';
        roundRectPath(ctx, revX, cy - 44, revW, 48, 24);
        ctx.fill();
        ctx.fillStyle = item.revisit === 'again' ? '#164434' : '#5B6962';
        ctx.textAlign = 'center';
        ctx.fillText(revText, revX + revW / 2, cy - 19);
        ctx.textAlign = 'left';
        rightLimit = revX - 18;
      }

      ctx.textBaseline = 'alphabetic';
      ctx.fillStyle = '#1E2A24';
      ctx.font = '800 48px ' + FONT;
      var nameX = padX + 92;
      ctx.fillText(fitText(ctx, item.name, rightLimit - nameX), nameX, cy - 2);

      ctx.fillStyle = '#5B6962';
      ctx.font = '500 31px ' + FONT;
      var memoText = item.memo ? ('“' + item.memo + '”') : (item.category + ' · 첫 방문');
      ctx.fillText(fitText(ctx, memoText, CARD_W - padX - nameX), nameX, cy + 46);
    });

    // footer
    ctx.strokeStyle = 'rgba(30,42,36,0.16)';
    ctx.lineWidth = 2;
    ctx.beginPath(); ctx.moveTo(padX, 1132); ctx.lineTo(CARD_W - padX, 1132); ctx.stroke();

    ctx.fillStyle = '#1F5E47';
    ctx.font = '800 27px ' + FONT;
    ctx.fillText('측정 주 ' + data.weekRange + ' · 방법론 v' + data.methodology + ' · 출처: GenRank.com', padX, 1186);

    ctx.fillStyle = '#5B6962';
    ctx.font = '500 24px ' + FONT;
    ctx.fillText('AI 6곳의 답변에서 이름이 나온 횟수 기반 후보입니다. 업체 품질·판매', padX, 1236);
    ctx.fillText('순위가 아니며, 방문 전 영업시간·가격을 확인하세요.', padX, 1276);

    return canvas;
  }

  // ---------------------------------------------------------------- report view
  function renderReport(index, profile) {
    return loadRegion(profile.regionSlug).then(function (regionData) {
      var state = loadState(profile.regionSlug);
      var missions = ensurePlan(profile, index, regionData, state);
      var weekStart = index.meta.week_start;
      var newWeek = !!(profile.lastSeenWeek && profile.lastSeenWeek !== weekStart);
      var stale = isStale(index);

      var visited = [];
      missions.forEach(function (m) {
        var p = getProgress(state, m.categoryKey);
        if (p.visited && p.chosenSlug) {
          var cat = regionData.categories[m.categoryKey];
          visited.push({
            mission: m,
            p: p,
            categoryLabel: missionLabel(m.categoryKey, regionData),
            catName: cat ? cat.name_ko : ''
          });
        }
      });

      var cardData = {
        regionName: regionData.region.full_name,
        weekStart: weekStart,
        weekRange: weekRangeText(weekStart),
        methodology: index.meta.methodology_version,
        count: visited.length,
        visited: visited.map(function (v) {
          return {
            name: v.p.chosenName || v.p.chosenSlug,
            category: v.categoryLabel,
            memo: v.p.memo || '',
            revisit: v.p.revisit || null,
            visitedAt: v.p.visitedAt || ''
          };
        })
      };

      var emptyHtml =
        '<div class="empty-state">' +
          '<p class="empty-title">아직 다녀온 곳이 없어요</p>' +
          '<p>미션 카드를 열어 후보 3곳 중 한 곳을 고르고, 다녀와서 ‘다녀왔어요!’를 눌러 보세요. 다녀온 곳이 쌓이면 이 자리에 첫 단골 카드가 만들어져요.</p>' +
          '<a class="btn primary" href="#/deck">미션 덱 열기</a>' +
        '</div>';

      var visitListHtml = visited.map(function (v) {
        var rev = v.p.revisit === 'again' ? '또 갈래요' : (v.p.revisit === 'once' ? '한 번은 됐어요' : '');
        return '<li class="visit-item">' +
          '<div class="visit-top"><strong>' + esc(v.p.chosenName || v.p.chosenSlug) + '</strong>' +
            '<span class="visit-cat">' + esc(v.categoryLabel) + '</span></div>' +
          (v.p.memo ? '<p class="visit-memo">“' + esc(v.p.memo) + '”</p>' : '') +
          '<p class="visit-meta">' + esc(v.p.visitedAt || '') + ' 방문' + (rev ? ' · ' + esc(rev) : '') + ' · ' + v.mission.week + '주차 미션</p>' +
        '</li>';
      }).join('');

      $('#main').innerHTML =
        '<section class="report">' +
          (newWeek ? '<div class="banner new-week" role="status"><strong>새 측정 주 ' + esc(weekStart) + '</strong> 스냅샷으로 리포트가 갱신됐어요.</div>' : '') +
          (stale ? '<div class="banner warn">오래된 측정 주예요. ' + esc(weekStart) + ' 측정 기준입니다.</div>' : '') +
          '<p class="eyebrow">' + esc(regionData.region.full_name) + ' · 4주 정착</p>' +
          '<h1>내 첫 단골 리포트</h1>' +
          '<p class="report-summary">' + esc(regionData.region.name_ko) + ' 4주 정착 · 첫 단골 <strong>' + visited.length + '곳</strong></p>' +
          '<div class="genrank-links">' +
            '<a class="genrank-link" href="' + esc(genrankRegionUrl(profile.regionSlug)) + '" target="_blank" rel="noopener">GenRank.com에서 ' + esc(regionData.region.name_ko) + ' 지역 페이지 보기 ↗</a>' +
            '<a class="genrank-link subtle" href="r/' + esc(profile.regionSlug) + '/">' + esc(regionData.region.name_ko) + ' 정적 페이지 보기 (검색·공유용) →</a>' +
          '</div>' +
          (visited.length ? (
            '<figure class="card-preview">' +
              '<img id="reportPreview" alt="내 첫 단골 카드 미리보기: ' + esc(regionData.region.name_ko) + ' 4주 정착, 첫 단골 ' + visited.length + '곳" width="' + CARD_W + '" height="' + CARD_H + '">' +
              '<figcaption>1080×1350 PNG 카드 · 측정 주 ' + esc(weekStart) + ' · 방법론 v' + esc(index.meta.methodology_version) + ' · 출처: GenRank.com</figcaption>' +
            '</figure>' +
            '<div class="report-actions">' +
              '<button type="button" class="btn primary" id="downloadCard">카드 PNG 저장</button>' +
              '<button type="button" class="btn secondary" id="shareCard" hidden>공유하기</button>' +
            '</div>' +
            '<h2 class="section-label">다녀온 곳</h2>' +
            '<ul class="visit-list">' + visitListHtml + '</ul>' +
            '<div class="report-actions"><a class="btn secondary" href="#/deck">미션 덱으로 돌아가기</a></div>'
          ) : emptyHtml) +
          '<p class="tiny">이 카드는 이 브라우저에 저장된 방문 기록으로 만들어져요. AI 6곳의 답변에서 이름이 나온 횟수 기반 후보이며, 업체 품질·판매 순위가 아닙니다. 방문 전 영업시간·가격을 확인하세요.</p>' +
        '</section>';

      if (visited.length) {
        var canvas = drawReportCard(cardData, 1);
        var dataUrl = canvas.toDataURL('image/png');
        var preview = $('#reportPreview');
        if (preview) preview.src = dataUrl;

        var safeRegion = String(regionData.region.name_ko || profile.regionSlug);
        var fileName = '첫단골-' + safeRegion + '-' + toISO(todayLocal()) + '.png';

        var dlBtn = $('#downloadCard');
        if (dlBtn) {
          dlBtn.addEventListener('click', function () {
            var a = document.createElement('a');
            a.href = dataUrl;
            a.download = fileName;
            a.rel = 'noopener';
            document.body.appendChild(a);
            a.click();
            setTimeout(function () { a.remove(); }, 800);
            toast('카드 PNG를 저장했어요');
          });
        }

        var shareBtn = $('#shareCard');
        if (shareBtn) {
          var canShareFiles = false;
          try {
            canShareFiles = !!(navigator.canShare && navigator.share);
          } catch (e) { canShareFiles = false; }
          if (canShareFiles) {
            shareBtn.hidden = false;
            shareBtn.addEventListener('click', function () {
              fetch(dataUrl).then(function (r) { return r.blob(); }).then(function (blob) {
                var file = new File([blob], fileName, { type: 'image/png' });
                if (navigator.canShare && navigator.canShare({ files: [file] })) {
                  return navigator.share({ files: [file], title: '내 첫 단골', text: '이사 온 동네에서 만난 첫 단골 카드' });
                }
                return navigator.share({ title: '내 첫 단골', text: '이사 온 동네에서 만난 첫 단골 카드' });
              }).catch(function () { /* user cancelled share */ });
            });
          }
        }
      }

      if (newWeek) {
        profile.lastSeenWeek = weekStart;
        saveProfile(profile);
      }
    });
  }

  // ---------------------------------------------------------------- router
  function rerenderKeepScroll() {
    var y = window.scrollY;
    return render().then(function () {
      window.scrollTo(0, y);
    });
  }

  function render() {
    var hash = location.hash || '#/';
    if (slowTimer) { clearTimeout(slowTimer); slowTimer = null; }
    var oldSlow = document.getElementById('slowFlag');
    if (oldSlow) oldSlow.remove();
    slowTimer = setTimeout(function () {
      var line = $('#metaLine');
      if (!line || document.getElementById('slowFlag')) return;
      var span = document.createElement('span');
      span.id = 'slowFlag';
      span.className = 'slow-flag';
      span.textContent = ' · 데이터 확인 중…';
      line.appendChild(span);
    }, 2500);
    function clearSlow() {
      if (slowTimer) { clearTimeout(slowTimer); slowTimer = null; }
      var el = document.getElementById('slowFlag');
      if (el) el.remove();
    }
    return loadIndex().then(function (index) {
      updateChrome(index, hash);
      var main = $('#main');
      if (hash === '#/' || hash === '#' || hash === '') {
        var p = loadProfile();
        if (p) return renderDeck(index, p);
        return renderOnboarding(index);
      }
      if (hash === '#/onboarding') return renderOnboarding(index);
      var profile = loadProfile();
      if (!profile) {
        history.replaceState(null, '', '#/onboarding');
        return renderOnboarding(index);
      }
      if (hash === '#/deck') return renderDeck(index, profile);
      var mMatch = hash.match(/^#\/m\/(\d+)$/);
      if (mMatch) return renderMission(index, profile, parseInt(mMatch[1], 10));
      if (hash === '#/report') return renderReport(index, profile);
      history.replaceState(null, '', '#/deck');
      return renderDeck(index, profile);
    }).then(function () {
      clearSlow();
      window.scrollTo(0, 0);
    }).catch(function (err) {
      clearSlow();
      renderError(err);
    });
  }

  var slowTimer = null;

  document.addEventListener('keydown', function (ev) {
    if (ev.key === 'Escape' && !$('#sheetRoot').hidden) closeSheet();
  });

  window.addEventListener('hashchange', function () { render(); });

  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', function () { render(); });
  } else {
    render();
  }
})();
