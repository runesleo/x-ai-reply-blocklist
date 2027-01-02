// ==UserScript==
// @name X AI Reply Blocker
// @namespace https://github.com/runesleo/x-ai-reply-blocklist
// @version 1.0.6
// @description 在 X 帖子详情页本地折叠公开名单中账号的回复，可逐条展开。
// @match https://x.com/*
// @run-at document-idle
// @noframes
// @grant none
// @license MIT
// ==/UserScript==

(() => {
'use strict';
// Generated from data/blocklist.json by scripts/build.js
const replyBlocklist = [
  ["kairo83e3uv","111234441"],
  ["lololsiyuan","1465211218512453634"],
  ["Onur69881335","1092712217487773696"],
  ["farrelaf07","1212546486086488064"],
  ["daenbnb","1634458321339179010"],
  ["ori_526kv","324467501"],
  ["dfdsvc6","1096479252029927424"],
  ["Jennife80677612","1588296700543741952"],
  ["wangpwi","2117978060201119744"],
  ["zhoukang258","2118243320074027008"],
  ["yingyoujingyou","2125132241940713472"],
  ["Jennifer4vnr","2069921080945344514"],
  ["OlogyAbby66558","2054822757058093056"],
  ["1YvetteHarrcqqc","2059391894204100608"],
  ["zengquanhong","835058892"],
  ["Tammyueb","2069930294833000450"],
  ["Tracynobd","2070230312538263552"],
  ["0BetseyFierro","2058920996170555392"],
  ["3kgt81","979799863167766528"],
  ["Sarahlmkbbx","2070135524900196352"],
  ["Tammyacsp","2069956521450934272"],
  ["July52068","831414362598318081"],
  ["erearen2200","1358216662114316288"],
  ["Amandakq8p","2070097271631323136"],
  ["INyoFACE1120","566032542"],
  ["fidanalizade4","764328698"],
  ["WhatMatters2","1138153260"],
  ["Pradeep25594405","1167001495255912449"],
  ["raulneto15","49794723"],
  ["oCharlenePeeldi","2058400638774427648"],
  ["iSaraPatterynvu","2060381559446736900"],
  ["KRatleff79968","2050459930931425280"],
  ["lokeshkaturi","130531109"],
  ["xLindseyWatjri4","2060271151188680709"],
  ["xPyQuc8DV5dDTm9","978541340832272385"],
  ["connorlwg1","2125170562708193280"],
  ["Danuarta_wira23","711377046170161153"],
  ["ShivamO43381419","1243166259962957825"],
  ["Cheezup","72556091"],
  ["lnyambura2010","1479870134"],
  ["Thanakr48382793","1452325970329886726"],
  ["KevinOB17809063","814949494613831681"],
  ["Ashley71009304","1298769307783045120"],
  ["ShenlongTunes","544801188"],
  ["0KarlaFord2cd1","2058377508794347520"],
  ["LMann33462","2048894212507054080"],
  ["Kideux_","4658433512"],
  ["tomoki84819462","576993608"],
  ["kMarylandLiitor","2060244775677087748"],
  ["girdharsen32","4304219493"],
  ["rohim29258054","1060610192381894657"],
  ["ShivashekarM","798807384957124608"],
  ["Brookemznv","2069990909140238336"],
  ["Peterry68848500","713982698327384064"],
  ["JordiCC2","2231639106"],
  ["Ivyptjm","2069027877748686849"],
  ["JeffHelton5","777215868350660608"],
  ["rajeshk33485545","1219664530357096454"],
  ["kaalubhai","76961918"],
  ["dramitsaraf","575099837"],
  ["iCandiceMajkrza","2058402250867793920"],
  ["Jackiejpfs","2070150947490144256"],
  ["Drishty17","874170963369250818"],
  ["Velmora_7","1459759839857737729"],
  ["PetrucciMonia","726860187718569984"],
  ["Michael_mcc7","2940993262"],
  ["MrWhich01","2047525874447388672"],
  ["freestyle_error","348797033"],
  ["SunspotAlgo","1927269319601209344"],
  ["ccllccllcl","885395762506375168"],
  ["gill_erica82805","2054042603935383552"],
  ["wikiva","340749238"],
  ["jadengaojy","2100469904222859265"],
  ["TtaoTtao04","2114415478407933952"],
  ["Doseja777","1793258453311397890"],
  ["xAshleyGonzhwae","2060266806443417607"],
  ["WestlandMIWatch","1023109416"],
  ["KurtzWhitn7966","2054818782745444354"],
  ["MdImtiy29932316","1093030796019982336"],
  ["karinasnetko222","832669387718946817"],
  ["hongchuang","103289742"],
  ["217dmax","1240091607006941185"],
  ["ManojRa87454379","1009736393931853825"],
  ["9ClareTempleton","2057074593287086081"],
  ["ElianoB78928","1924902096039772161"],
  ["gronda_lino","1916372462"],
  ["Hannahhbdp","2070111910742089728"],
  ["PrinceyGyadu","3502889249"],
  ["Micaela56890385","996838846116646913"],
  ["MohdMurtazaAbi1","1253503416078348291"],
  ["gmjhc4","769981830632267777"],
  ["pJanetteMye4xft","2059045771475873792"],
  ["Beikfu","2070000718262480896"],
  ["Lanapukdk","2069957316007329792"],
  ["carnivalboi","401065217"],
  ["fJanRichardmufz","2058645199853637632"],
  ["Bader00194730","761497176350531585"],
  ["eAndreaGall5ini","2058400856056209408"],
  ["OFTypewriter","286516713"],
  ["Brittanygmjyt","2069916830160789504"],
  ["ladyk96800","2054820797961629696"],
  ["Sonukum43378254","1407432651653353475"],
  ["GueritAurelien","809889158520918016"],
  ["urbanoverlay","108632233"],
  ["Carolhdyk","2069989921104732162"],
  ["ZzwUCoKvhLfBZkx","1367111434941816833"],
  ["chnzhny58599734","1773352838422286336"],
  ["ohyahaw","1050779811319173124"],
  ["dd6267368","1944321026890084352"],
  ["RajeevC36190675","1202488712082288640"],
  ["F_Widiyanto678","1896396771162808320"],
  ["army_baghel","1487322045683990536"],
  ["TriciaHine80426","2052529457550802950"],
  ["illilly5","1268566468616163331"],
  ["hRuthHesstrnk","2058740170216640512"],
  ["RomeroAlis17523","2054820753086840832"],
  ["Rohitkumar8971","4713586214"],
  ["Sherricmwy","2069999880173400065"],
  ["cJackieButl9tto","2060383815239909379"],
  ["Carpley","191854580"],
  ["Farheen42682457","1815090396063465472"],
  ["mfarazkhan3","625052239"],
  ["Sandrairhpr","2070158983168458753"],
  ["MarkRobiso","2393960630"],
  ["jacopeus","1338693026089029635"],
  ["talbott_ti75139","2055706209907281920"],
  ["Krishna42900942","1101430869208657920"],
  ["JNicola44875171","1742421803820269568"],
  ["rbati_naoufal","2547659302"],
  ["Adrianay2ea","2070047885073268736"],
  ["Allisonswymu","2070067414297931776"],
  ["NikulaTesla","1455853232534659073"],
  ["jake38321044","1306516814"],
  ["johnyfdps","2127258867478548480"],
  ["SACHINP38538549","760351801480736768"]
];

function createReplyFilter(accounts) {
  const handles = new Set(accounts.map(([name]) => name.toLowerCase()));
  const ids = new Set(accounts.map(([, id]) => id));

  function threadId(path) {
    return /^\/(?:[a-z0-9_]{1,15}|i\/web)\/status\/(\d+)\/?$/i.exec(path)?.[1] ?? null;
  }

  function localPath(href) {
    if (!href) return '';
    try {
      const url = new URL(href, 'https://x.com/');
      return url.origin === 'https://x.com' ? url.pathname : '';
    } catch {
      return '';
    }
  }

  function match(root, profile, permalink, userId) {
    const author = /^\/([a-z0-9_]{1,15})\/?$/i.exec(localPath(profile))?.[1]?.toLowerCase();
    const post = /^\/([a-z0-9_]{1,15})\/status\/(\d+)\/?$/i.exec(localPath(permalink));
    if (!root || !author || post?.[1].toLowerCase() !== author) return null;
    // Snowflakes can differ by less than Number's precision.
    if (BigInt(post[2]) <= BigInt(root)) return null;
    const listed = userId ? ids.has(userId) : handles.has(author);
    return listed ? post[2] : null;
  }

  return { threadId, match };
}

(() => {
  'use strict';
  const filter = createReplyFilter(replyBlocklist);
  const tweet = 'article[data-testid="tweet"]';
  const quote = 'div[role="link"], [data-testid="quoteTweet"]';
  const active = new Map();
  let thread;
  let seenRoot = false;
  let scheduled = false;

  function restore(article) {
    const state = active.get(article);
    if (!state) return;
    state.button.remove();
    if (!state.expanded) article.style.setProperty('display', state.display, state.priority);
    active.delete(article);
  }

  function collapse(article, id, name) {
    const previous = active.get(article);
    if (previous?.id === id && previous.button === article.previousElementSibling) return;
    restore(article);
    const button = document.createElement('button');
    button.type = 'button';
    button.style.cssText = 'display:block;box-sizing:border-box;max-width:100%;padding:10px 16px;' +
      'background:#e8f5ff;color:#08446c;font:inherit;font-size:14px;overflow-wrap:anywhere;' +
      'cursor:pointer;text-align:start;border:0;border-radius:12px;margin:6px 0';
    const state = {
      id, button, expanded: false, display: article.style.display,
      priority: article.style.getPropertyPriority('display')
    };
    function render() {
      button.setAttribute('aria-expanded', String(state.expanded));
      button.textContent = (state.expanded ? '收起' : '展开') + ' @' + name + ' 的回复（本地名单）';
      if (state.expanded) article.style.setProperty('display', state.display, state.priority);
      else article.style.setProperty('display', 'none', 'important');
    }
    button.addEventListener('click', event => {
      event.stopPropagation();
      state.expanded = !state.expanded;
      render();
    });
    active.set(article, state);
    article.before(button);
    render();
  }

  function scan() {
    scheduled = false;
    const root = filter.threadId(location.pathname);
    if (root !== thread) {
      for (const article of active.keys()) restore(article);
      thread = root;
      seenRoot = false;
    }
    if (!root) return;

    const column = document.querySelector('[data-testid="primaryColumn"]');
    const keep = new Set();
    if (column) {
      // The focal post's time is below its body. Replies put it in the byline.
      // Ignore embedded quotes, which can carry their own name and timestamp.
      const rows = column.querySelectorAll(tweet + ', [data-testid="cellInnerDiv"] h2');
      for (const article of rows) {
        if (!article.matches(tweet)) {
          if (seenRoot && !article.closest(tweet)) break;
          continue;
        }
        if (article.parentElement.closest(tweet)) continue;
        const header = article.querySelector('[data-testid="User-Name"]');
        if (!header || header.closest(quote)) continue;
        const time = [...article.querySelectorAll('time')].find(el =>
          el.closest(tweet) === article && !el.closest(quote));
        const link = time?.closest('a[href]');
        if (!link) continue;
        if (link.origin === location.origin && filter.threadId(link.pathname) === root) {
          seenRoot = true;
          continue;
        }
        if (!seenRoot || !header.contains(link)) continue;
        const profile = header.querySelector('a[href]');
        const userId = header.dataset.userId || article.dataset.userId;
        const id = filter.match(root, profile?.href, link.href, userId);
        if (id) {
          collapse(article, id, profile.pathname.split('/')[1]);
          keep.add(article);
        }
      }
    }
    // X recycles timeline cells and can remove the focal post while scrolling.
    for (const article of active.keys()) if (!keep.has(article)) restore(article);
  }

  function schedule() {
    if (scheduled || (!thread && !filter.threadId(location.pathname))) return;
    scheduled = true;
    requestAnimationFrame(scan);
  }

  new MutationObserver(schedule).observe(document.documentElement, {
    subtree: true, childList: true, attributeFilter: ['href', 'data-testid', 'data-user-id', 'role']
  });
  window.addEventListener('popstate', schedule);
  window.navigation?.addEventListener('currententrychange', schedule);
  scan();
})();
})();
