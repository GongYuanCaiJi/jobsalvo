#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
board_check —— 看板的介面規矩,由程式擋,不靠誰記得。

為什麼要這支:排除清單、抓網頁鐵律、連結驗證那些早就寫死在程式裡,換誰接手都不會壞;
但「介面怎麼行為」這一整套(面板預設關、破壞性動作在哪、選單往哪開、卡片不重複講同一件事)
如果只存在對話裡,下一個改 board.js 的人(或 agent)不會知道,改壞了也沒人擋。
這支把那些規矩變成會失敗的檢查。

做法:用 shot.py 既有的沙箱(複製一份看板、另起一個 server)＋無頭 Chrome 實際載入頁面,
逐條驗行為。動到的是副本,不會碰他真正的看板與標記。

用法:
  uv run python tools/board_check.py            # 全部檢查,有問題回傳非 0
  uv run python tools/board_check.py --quiet    # 只在失敗時輸出
  uv run python tools/board_check.py --fast     # 改介面時先跑的快版:跳過慢檢查;搭配 --only 時仍跑指定項目
  uv run python tools/board_check.py --timing   # 最後列出每一條花幾秒
reconcile 換外殼之前會先在副本上跑這支(完整版,不用 --fast),沒過就不換。
等法:用 T.until(條件) / T.idle()(頁面沒有在路上的請求、沒有排著的存檔)/ T.resync(),不要寫死秒數;
機器忙的時候固定秒數等不到,閒的時候又白等。只有要證明「過了多久還是沒發生」才用固定秒數。
改到存檔或看板程式時,也要先跑 uv run pytest -n auto --dist worksteal(PR 按 Ready 後 CI 會跑,commit 時不跑)。
"""
import os,sys,json,argparse,tempfile,re,time,subprocess,copy
import urllib.request, urllib.parse
from contextlib import ExitStack
from unittest import mock
HERE=os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0,HERE)

import shot   # 沙箱 + CDP 客戶端(同一份,不另寫)

# 每條規矩 = 一段在頁面裡跑的 JS,回傳空字串代表過,回傳字串代表壞在哪。
CHECKS: list[tuple] = [
  ('重整後公司全部收起來',"""
   return [...document.querySelectorAll('#app .cogrp[open]')].length===0 ? ''
     : '有 '+[...document.querySelectorAll('#app .cogrp[open]')].length+' 家一進來就是展開的';
 """),
 # 差不多的東西不應該做出好幾個版本。
 # 每一頁都掃:開合只准是 fold 那一個元件,不准再有自己寫的文字箭頭(下拉選單的 ▾ 是選單,不算)。
 ('整個看板的開合只有一種(每一頁都一樣的箭頭、預設收起)',"""
   var bad=[], tabs=[...document.querySelectorAll('[data-tab]')].map(function(t){return t.getAttribute('data-tab');});
   var cur=(document.querySelector('.tab.on')||{}).getAttribute&&document.querySelector('.tab.on').getAttribute('data-tab');
   for(var i=0;i<tabs.length;i++){
     document.querySelector('[data-tab="'+tabs[i]+'"]').click(); await T.idle();
     var hs=document.querySelectorAll('#app .cogrp>summary'); if(hs[0]&&!hs[0].parentNode.open)hs[0].click();
     var d=[...document.querySelectorAll('details:not(.fold)')];
     if(d.length)bad.push(tabs[i]+' 有 '+d.length+' 個開合不是同一個元件');
     var g=[...document.querySelectorAll('summary,button')].filter(function(el){
       return /[▾▴▸◂]/.test(el.textContent)&&!el.closest('[data-ctl]');});
     if(g.length)bad.push(tabs[i]+' 有 '+g.length+' 個地方還用文字箭頭');
     var op=[...document.querySelectorAll('details.fold[open]')].filter(function(x){return !x.classList.contains('cogrp');});
     if(op.length)bad.push(tabs[i]+' 一進來就開著:'+op.map(function(x){return x.getAttribute('data-fold');}).join('、'));
     if(hs[0]&&hs[0].parentNode.open)hs[0].click();}
   if(cur)document.querySelector('[data-tab="'+cur+'"]').click();
   await T.idle();
   return bad.join('；');
 """),
 ('頂部面板預設都關著',"""
   var bad=[];
   var c=document.querySelector('.cuts-d'); if(c&&c.open)bad.push('切角');
   var n=document.getElementById('noteswrap'); if(n&&n.style.display!=='none')bad.push('我的想法');
   var f=document.getElementById('filterbox'); if(f&&f.style.display!=='none')bad.push('搜尋標籤');
   var fd=document.getElementById('finddet'); if(fd&&fd.open)bad.push('找新職缺');
   return bad.length?bad.join('、')+' 預設是開的':'';
 """),
 ('篩選控制項一進來就看得到且形狀一致',"""
   var b=[...document.querySelectorAll('[data-ctl]')];
   if(b.length<4)return '控制項只有 '+b.length+' 個(應該 4 個以上)';
   var bad=b.filter(function(x){return !x.querySelector('.ctl-k')||!x.querySelector('.ctl-v');});
   return bad.length?bad.length+' 個控制項長得不一樣':'';
 """),
 ('選單一律從按鈕下方展開',"""
   var b=[...document.querySelectorAll('[data-ctl]')], bad=[];
   for(var i=0;i<b.length;i++){
     b[i].click();
     var m=document.getElementById('ctlmenu');
     if(!m){bad.push(b[i].textContent.trim()+':沒展開');continue;}
     var br=b[i].getBoundingClientRect(), mr=m.getBoundingClientRect();
     if(mr.top<br.bottom-2)bad.push(b[i].querySelector('.ctl-k').textContent+':往上開');
     if(mr.right>innerWidth-2||mr.left<2)bad.push(b[i].querySelector('.ctl-k').textContent+':超出畫面');
     b[i].click();
   }
   return bad.join('；');
 """),
 ('篩選選單上寫幾張,選了這一頁就是幾張(進板、上架、應徵人數)',"""
   document.querySelector('[data-tab="all"]').click(); await T.idle();
   var bad=[], names=['range','open','crowd'];
   for(var i=0;i<names.length;i++){
     var sel='[data-ctl="'+names[i]+'"]';
     if(!document.querySelector(sel)){bad.push(names[i]+' 這顆不見了');continue;}
     document.querySelector(sel).click(); await T.idle();
     var opts=[].slice.call(document.querySelectorAll('#ctlmenu .ctlopt')).map(function(o){
       return [o.getAttribute('data-val'),o.querySelector('span').textContent,+((o.querySelector('b')||{}).textContent||0)];});
     document.querySelector(sel).click(); await T.idle();
     for(var k=0;k<opts.length;k++){
       document.querySelector(sel).click(); await T.idle();
       document.querySelector('#ctlmenu .ctlopt[data-val="'+opts[k][0]+'"]').click(); await T.idle();
       var shown=+((document.querySelector('.rvbar-t b')||{}).textContent||0);
       if(shown!==opts[k][2])bad.push(opts[k][1]+':選單寫 '+opts[k][2]+' 張,選了是 '+shown+' 張');
     }
     document.querySelector(sel).click(); await T.idle();
     document.querySelector('#ctlmenu .ctlopt[data-val="0"]').click(); await T.idle();
   }
   return bad.join('；');
 """),
 ('篩選:門檻可以自己填、分類可以勾好幾個、組合存成常用條件一按就套用;沒有這些資料的頁不多出按鈕',"""
   var bad=[], q=function(x){return document.querySelector(x);}, app=function(k){return q('#app [data-ctl="'+k+'"]');};
   var shown=function(){return +((q('.rvbar-t b')||{}).textContent||0);};
   async function press(el,what){if(!el){bad.push('找不到'+what); return false;} el.click(); await T.idle(); return true;}
   async function pick(k,v){await press(app(k),k+' 這顆'); var o=q('#ctlmenu .ctlopt[data-val="'+v+'"]'), n=o?+((o.querySelector('b')||{}).textContent||0):-1; await press(o,k+' 的「'+v+'」'); return n;}
   async function own(k,v){await press(app(k),k+' 這顆'); var i=q('#ctlmenu .ctlown input'); if(!i){bad.push(k+' 不能自己填'); return;} i.value=v; i.form.requestSubmit(); await T.idle();}
   q('[data-tab="like"]').click(); await T.idle();
   if(q('#app [data-moref]'))bad.push('喜歡頁的卡沒有分類資料,卻多了「更多條件」');
   if(q('#app [data-fsave]')||app('saved'))bad.push('沒設條件、沒存過,卻多了常用條件的按鈕');
   q('[data-tab="all"]').click(); await T.idle(); var all=shown();
   // 應徵人數:只認 agent 交的整數(5、45、沒有上限);舊卡「兩週內 0~5 人」算查不到
   var few=await pick('crowd','5'); if(shown()!==1||few!==1)bad.push('5 人以下該只有 1 張(選單寫 '+few+'、畫面 '+shown()+')');
   await own('crowd','45'); if(shown()!==2)bad.push('自己填 45 人以下該有 2 張,畫面 '+shown());
   if(!/45 人以下/.test((app('crowd')||{}).textContent||''))bad.push('自己填的門檻沒寫在按鈕上');
   await press(app('crowd'),'應徵人數'); await press(q('#ctlmenu [data-funk="crowd"]'),'「查不到的也留著」');
   if(shown()!==all-1)bad.push('查不到的也留著:該只少「沒有上限」那 1 張,'+all+' → '+shown());
   await press(q('#app [data-clearall]'),'清掉條件'); if(shown()!==all)bad.push('清掉條件沒有還原');
   await press(q('#app [data-moref]'),'「更多條件」');
   var a=await pick('workplace','遠端'), one=shown(), menu=!!q('#ctlmenu');
   if(!menu)bad.push('勾一個分類選單就收掉,不能連續勾');
   var b=q('#ctlmenu .ctlopt[data-val="混合"]'); await press(b,'混合'); var two=shown();
   if(!a||one!==a||two<=one)bad.push('分類複選:選單寫 '+a+'、勾一個 '+one+'、勾兩個 '+two);
   await press(app('workplace'),'上班方式'); if(q('#ctlmenu'))await press(app('workplace'),'上班方式');
   await own('pay','105000'); var combo=shown();
   if(!combo||combo>=two)bad.push('兩種條件沒有一起算:'+two+' → '+combo);
   await press(q('#app [data-fsave]'),'「存成常用條件」'); var nm=q('#fsave-n'); if(!nm)return bad.concat('沒有問名字').join('；');
   nm.value='示範組合'; nm.form.requestSubmit(); await T.idle();
   var st=(await T.state())['__filters__']||[]; if(st.length!==1||st[0].n!=='示範組合')bad.push('常用條件沒存進看板:'+JSON.stringify(st));
   await press(q('#app [data-clearall]'),'清掉條件');
   await press(app('saved'),'常用條件'); await press(q('#ctlmenu .ctlrow .ctlopt'),'存好的那一組');
   if(shown()!==combo)bad.push('套用常用條件後是 '+shown()+' 張,存的時候是 '+combo);
   if(!/示範組合/.test((app('saved')||{}).textContent||''))bad.push('套用中的那一組名字沒寫出來');
   await press(app('saved'),'常用條件'); await press(q('#ctlmenu [data-fdel]'),'刪掉常用條件');
   if(((await T.state())['__filters__']||[]).length||app('saved'))bad.push('刪掉的常用條件還在');
   await press(q('#app [data-clearall]'),'清掉條件'); await press(q('#app [data-moref]'),'收起');
   return bad.join('；');
 """,'no_setup',{'viewports':['wide','mobile'],'fresh_page':True}),
 ('破壞性動作固定在卡片右側那條',"""
   document.querySelector('[data-tab="none"]').click(); await T.idle();
   var h=document.querySelectorAll('#app .cohead')[0]; if(!h)return '看板上沒有公司列';
   h.click();
   var card=document.querySelector('#app article[data-fid]');
   if(!card){return '展開後沒有卡片';}
   var bad=[];
   if(card.querySelector('.fb-btns [data-rm]')||card.querySelector('.fb-btns [data-s=\\"techerr\\"]'))
     bad.push('心情列又出現一顆破壞性動作');
   var right=card.querySelector('.sr-r');
   if(!right||!right.querySelector('[data-rm]'))bad.push('右側那條沒有移除鈕');
   h.click();
   return bad.join('；');
 """),
 ('卡片不重複講同一件事',"""
   document.querySelector('[data-tab="none"]').click(); await T.idle();
   var h=document.querySelectorAll('#app .cohead')[0]; if(!h)return '看板上沒有公司列';
   h.click();
   var card=document.querySelector('#app article[data-fid]'); if(!card){h.click();return '展開公司列沒有卡';}
   var bad=[];
   if(card.querySelectorAll('.facts').length!==1)bad.push('事實行 '+card.querySelectorAll('.facts').length+' 個');
   var kk=[...card.querySelectorAll('.srk')].map(function(x){return x.textContent;});
   var dup=kk.filter(function(x,i){return kk.indexOf(x)!==i;});
   if(dup.length)bad.push('摘要欄位重複:'+dup.join(','));
   h.click();
   return bad.join('；');
 """),
 ('主要按鈕摸得到(高度 ≥32px)',"""
   document.querySelector('[data-tab="none"]').click(); await T.idle();
   var h=document.querySelectorAll('#app .cohead')[0]; if(!h)return '看板上沒有公司列';
   h.click();
   var card=document.querySelector('#app article[data-fid]'); if(!card){h.click();return '展開公司列沒有卡';}
   var small=[...card.querySelectorAll('button')].filter(function(b){
     var r=b.getBoundingClientRect(); return r.height>0&&r.height<32;}).map(function(b){return b.textContent.trim();});
   h.click();
   return small.length?small.join(' / '):'';
 """),
 # 面試題庫是投遞流程的最後一站(🎤 面試準備)。現場要立刻用的東西必須 100% 是有用資訊,
 # 也沒必要把所有東西擠在同一個區塊。所以題目照每題走到哪一站分成流水線(還沒答→答過第一輪→磨合中→定案),一站一列預設收起;
 # 點開一題是逐字稿,題組的子題按鈕只顯示那一問的段落,大字讀稿開得起來、關得掉。
 ('面試準備:面試一場一行照面試時間排、點進那一場看面試時間和在面什麼、題目照出處分區、改出處與記面試時間、從題庫勾題;題目上不寫任何公司;題庫是流水線四站、題目一題不少;點開是逐字稿;大字讀稿開得起來',"""
   var t=document.querySelector('[data-tab="iv"]'); if(!t)return '沒有 🎤 面試準備那一籤';
   t.click(); await T.idle();
   var bad=[];
   var tabIv=document.querySelector('#app [data-ivview="iv"]'), tabBank=document.querySelector('#app [data-ivview="bank"]');
   if(!tabIv||!tabBank)return '沒有「面試」「題庫」兩個頁籤';
   // 面試:一場一行(面試 100 家也只是 100 行),只有記成面試中/Offer 的卡;已結束但記過題目的收在下面
   tabIv.click(); await T.idle();
   var st0=await T.state(), live=Object.keys(st0).filter(function(k){var f=st0[k];
     return f&&typeof f==='object'&&!Array.isArray(f)&&f.app==='sent'&&(f.oc==='iv'||f.oc==='offer')&&!f.rm;});
   var top=[...document.querySelectorAll('#app > .ivlist > .iv-jrow')].map(function(b){return b.getAttribute('data-ivopen');});
   if(top.length!==live.length||top.some(function(c){return live.indexOf(c)<0;}))bad.push('面試清單列了 '+top.length+' 場,記成面試中/Offer 的是 '+live.length+' 場');
   // 面試準備那頁一進來就是面試:填表進度那一列不放這頁(2026-10-12 他:「我完全找不到題目在哪裡」)
   var fl=document.getElementById('filllistbar'); if(fl&&fl.textContent.trim())bad.push('面試準備頁上面還攤著填表進度');
   if(document.querySelector('[data-ctl="ivjob"]'))bad.push('面試準備頁又出現選公司的選單');
   var ended=[...document.querySelectorAll('#app details .iv-jrow')], kidIds=[];
   var anyRow=document.querySelector('#app .iv-jrow');
   if(!anyRow&&ended.length){var ef=ended[0].closest('details'); ef.querySelector('summary').click(); await T.idle(); anyRow=ended[0];}
   if(anyRow){
     anyRow.click(); await T.idle();
     if(!document.querySelector('#app .iv-ptitle')||!document.querySelector('#app .iv-job'))bad.push('點進一場沒看到是哪個缺、在面什麼');
     var cnt=function(){return parseInt((document.querySelector('#app .applyhd .n')||{}).textContent||'-1',10);};
     var n0=cnt(), r0=document.querySelectorAll('#app details.ivrow').length;
     if(n0!==r0)bad.push('一場寫 '+n0+' 題,底下列了 '+r0+' 題');
     // 準備面試用不到的日子不上這頁(投遞日、記成面試中那天);面試時間一輪一行
     if(/開始面試|已投出/.test(document.getElementById('app').textContent))bad.push('面試頁又出現投遞日或「開始面試」的日子');
     if(!document.querySelector('#app .iv-rounds'))bad.push('點進一場沒有面試時間那一塊');
     // 題目照出處分區,順序固定(我被問過→這家考過→別家考過→預想的);每一題的出處跟它在的那一區一樣
     var ORDER=['me','this','other','guess'], NAME={me:'我被問過',this:'這家考過',other:'別家考過',guess:'預想的'};
     var grps=[...document.querySelectorAll('#app [data-ivsrcgrp]')].map(function(g){return g.getAttribute('data-ivsrcgrp');});
     if(grps.some(function(g,i){return i&&ORDER.indexOf(g)<ORDER.indexOf(grps[i-1]);}))bad.push('出處分區的順序亂了:'+grps.join('、'));
     // 每一區寫的題數 = 那一區畫出來的題數(追問收在原題那一區,算在那一區)
     document.querySelectorAll('#app [data-ivsrcgrp]').forEach(function(g){var w=parseInt((g.querySelector('.iv-srch .n')||{}).textContent||'-1',10), got=g.querySelectorAll('details.ivrow').length;
       if(w!==got)bad.push('「'+NAME[g.getAttribute('data-ivsrcgrp')]+'」寫 '+w+' 題,底下列了 '+got+' 題');});
     // 原題定案不代表追問都定案:有追問的那一行要寫還有幾題沒定案,跟收在裡面的追問對得上
     document.querySelectorAll('#app details.ivrow[data-iv]').forEach(function(r){var ks=[...r.querySelectorAll(':scope>.iv-body>.iv-kids details.ivrow')];
       var c=r.querySelector(':scope>summary [data-ivpend]'); if(!ks.length){if(c)bad.push(r.getAttribute('data-iv')+' 沒有追問,那一行卻寫了追問');return;}
       var want=ks.filter(function(k){return !k.querySelector(':scope>summary .iv-st.st-final');}).length;
       if(!c||+c.getAttribute('data-ivpend')!==want||c.textContent.indexOf(want?want+' 題還沒定案':'都定案')<0)
         bad.push(r.getAttribute('data-iv')+' 的追問有 '+want+' 題沒定案,那一行寫「'+(c?c.textContent:'')+'」');});
     document.querySelectorAll('#app [data-ivsrcgrp]').forEach(function(g){var want=NAME[g.getAttribute('data-ivsrcgrp')];
       g.querySelectorAll(':scope>.ivlist>details.ivrow>.iv-body>.iv-srcfoot .iv-cite:first-child').forEach(function(c){
         if(c.textContent.replace('出處','').trim().indexOf(want)!==0)bad.push('「'+want+'」那一區有一題寫的出處是'+c.textContent);});});
     // 改出處:在這場裡按「編輯」,同一個框改出處;選「這家考過」不附出處要擋下來;附了就搬到那一區;再改回原本
     var openEd=async function(q){var b=document.querySelector('#app [data-ivedit="'+q+'"][data-ivjob]'); if(!b)return false;
       b.click(); await T.until(function(){return document.getElementById('ive-src');},5000); return !!document.getElementById('ive-src');};
     var inGrp=function(g,q){return document.querySelector('#app [data-ivsrcgrp="'+g+'"] [data-ivedit="'+q+'"]');};
     var sbt=document.querySelector('#app [data-ivsrcgrp="guess"] [data-ivedit][data-ivjob]');
     if(!sbt)bad.push('預想的那一區沒有「編輯」');
     else{var sq=sbt.getAttribute('data-ivedit');
       if(!await openEd(sq))bad.push('在這場裡編輯一題,框裡沒有出處');
       else{document.getElementById('ive-src').value='this'; document.getElementById('ive-cite').value=''; document.querySelector('#rzmodal [data-ivesave]').click(); await T.idle();
         if(!document.getElementById('ive-src'))bad.push('查到的考題沒附出處也存得進去');
         else{document.getElementById('ive-cite').value='面試趣 2026-06-21 那篇'; document.getElementById('ive-quote').value='板子檢查的原文';
           document.querySelector('#rzmodal [data-ivesave]').click(); await T.idle();
           if(!document.getElementById('ive-src'))bad.push('查到的考題出處沒有網址(點不進那一篇)也存得進去');
           document.getElementById('ive-quote').value=''; document.getElementById('ive-cite').value='https://interview.example/check';
           document.querySelector('#rzmodal [data-ivesave]').click(); await T.idle();
           if(!document.getElementById('ive-src'))bad.push('查到的考題沒貼原文也存得進去');
           document.getElementById('ive-quote').value='板子檢查的原文'; document.querySelector('#rzmodal [data-ivesave]').click();
           await T.until(function(){return inGrp('this',sq);},5000);
           var ft=inGrp('this',sq)&&inGrp('this',sq).closest('details.ivrow');
           if(ft&&!ft.querySelector('.iv-srcfoot a[href="https://interview.example/check"]'))bad.push('出處的網址沒變成點得進去的連結');
           if(ft&&(ft.querySelector('.iv-srcfoot')||{}).textContent.indexOf('原文板子檢查的原文')<0)bad.push('出處底下沒顯示原文');
           if(!inGrp('this',sq))bad.push('改成這家考過,那一題沒搬到這家考過那一區');
           else if(await openEd(sq)){document.getElementById('ive-src').value='guess'; document.getElementById('ive-cite').value=''; document.getElementById('ive-quote').value='';
             document.querySelector('#rzmodal [data-ivesave]').click();
             await T.until(function(){return inGrp('guess',sq);},5000);}}}
       var x0=document.querySelector('#rzmodal .rzm-x'); if(x0){x0.click(); await T.idle();}
       if(cnt()!==n0)bad.push('改出處之後這場的題數變了');}
     // 編輯框開著的時候,別的地方(agent)先存了同一題:這邊再按儲存要擋下,不能整題蓋掉
     var cq=document.querySelector('#app [data-ivedit][data-ivjob]');
     if(cq&&await openEd(cq.getAttribute('data-ivedit'))){var cid=cq.getAttribute('data-ivedit');
       var other=await fetch('/api/bank/form?id='+encodeURIComponent(cid)).then(function(r){return r.json();});
       await fetch('/api/bank',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({op:'put',item:other.form})});
       var before=document.getElementById('ive-script').value; document.getElementById('ive-script').value=before+' 板子檢查:晚一步存的';
       document.querySelector('#rzmodal [data-ivesave]').click(); await T.idle();
       var after=await fetch('/api/bank/form?id='+encodeURIComponent(cid)).then(function(r){return r.json();});
       if(!document.getElementById('ive-src'))bad.push('別人先存了同一題,這邊再存還是存進去了(編輯框關了)');
       if(after.form.script.indexOf('板子檢查:晚一步存的')>=0)bad.push('別人先存了同一題,這邊晚一步存的整題蓋掉了別人的');
       var x1=document.querySelector('#rzmodal .rzm-x'); if(x1){x1.click(); await T.idle();}}
     // 在某一題底下加追問:框裡預設就是那一題的追問,出處也在同一個框(不存,只看框)
     var kb=document.querySelector('#app [data-ivkid][data-ivjob]');
     if(!kb)bad.push('題目底下沒有「＋ 加一題追問」');
     else{var kq=kb.getAttribute('data-ivkid'); kb.click(); await T.until(function(){return document.getElementById('ive-parent');},5000);
       var pf=document.getElementById('ive-parent');
       if(!pf||pf.value!==kq)bad.push('按「＋ 加一題追問」,框裡追問哪一題不是那一題');
       if(!document.getElementById('ive-src'))bad.push('在這場加追問,框裡沒有出處');
       var x1=document.querySelector('#rzmodal .rzm-x'); if(x1){x1.click(); await T.idle();}}
     // 記一輪面試時間:存了出現在那一塊、刪了回原本
     var nr0=document.querySelectorAll('#app .iv-round').length, add=document.querySelector('#app .iv-round-acts [data-ivround][data-ivat=""]');
     if(!add)bad.push('沒有「記一輪面試時間」');
     else{add.click(); await T.idle();
       document.getElementById('ivr-date').value='2031-01-02'; document.getElementById('ivr-time').value='09:30';
       [['ivr-date','日期'],['ivr-time','時間'],['ivr-how','怎麼面'],['ivr-where','在哪'],['ivr-note','備註']].forEach(function(f){var el=document.getElementById(f[0]), k=el.labels&&el.labels[0];
         if(!k||k.textContent.trim()!==f[1]||k.closest('.cfg-row').querySelectorAll('.cfg-in').length!==1)bad.push('記時間的視窗:#'+f[0]+' 沒有自己那一行、綁在那一格的名字「'+f[1]+'」');});
       document.getElementById('ivr-how').value='電話'; document.getElementById('ivr-where').value='https://meet.example/abc-defg-hij';
       document.querySelector('#rzmodal [data-ivrsave]').click();
       await T.until(function(){return document.querySelectorAll('#app .iv-round').length===nr0+1;},5000);
       var nr=[...document.querySelectorAll('#app .iv-round')].filter(function(r){return r.textContent.indexOf('01/02（四） 09:30 電話')>=0;})[0];
       if(!nr)bad.push('記了一輪 2031-01-02 09:30 電話,那一塊沒出現「01/02（四） 09:30 電話」');
       else{var wl=nr.querySelector('.iv-round-w a');
         if(!wl||wl.textContent.trim()!=='開連結↗'||wl.getAttribute('href')!=='https://meet.example/abc-defg-hij')bad.push('面試在哪裡填了視訊連結,那一輪的連結字不是「開連結↗」('+(wl?wl.textContent.trim():'沒有連結')+')');nr.querySelector('[data-ivround]').click(); await T.idle(); document.querySelector('#rzmodal [data-ivrdel]').click();
         await T.until(function(){return document.querySelectorAll('#app .iv-round').length===nr0;},5000);
         if(document.querySelectorAll('#app .iv-round').length!==nr0)bad.push('刪掉那一輪之後沒回到原本');}}
     // 追問收在原題裡面,不另佔一行
     kidIds=[...document.querySelectorAll('#app .iv-kids details.ivrow[data-iv]')].map(function(k){return k.getAttribute('data-iv');});
     document.querySelectorAll('#app .iv-kids details.ivrow').forEach(function(k){
       if(!k.parentNode.closest('details.ivrow'))bad.push('追問沒收在原題裡');});
     // 從這場拿掉:少一題,按復原放回來(出處照舊)
     var rmb=document.querySelector('#app details.ivrow [data-ivlink]');
     if(!rmb)bad.push('題目底下沒有「從這場拿掉」');
     else{var rq=rmb.getAttribute('data-ivlink'), rg=rmb.closest('[data-ivsrcgrp]').getAttribute('data-ivsrcgrp'); rmb.click();
       await T.until(function(){return cnt()===n0-1;},5000);
       if(cnt()!==n0-1)bad.push('從這場拿掉之後題數沒少('+n0+'→'+cnt()+')');
       var ub=document.querySelector('#snack.on .snack-undo'); if(!ub)bad.push('從這場拿掉沒有復原');
       else{ub.click(); await T.until(function(){return document.querySelector('#app [data-ivsrcgrp="'+rg+'"] [data-ivlink="'+rq+'"]');},5000);
         if(!document.querySelector('#app [data-ivsrcgrp="'+rg+'"] [data-ivlink="'+rq+'"]'))bad.push('復原之後那一題沒回到原本的出處那一區');}}
     // 從題庫勾題:勾了這場多一題、取消回原本;題目不被複製
     var pk=document.querySelector('#app [data-ivpick]'); if(!pk)bad.push('那一場沒有「從題庫加題」');
     else{pk.click(); await T.idle();
       var cb=[...document.querySelectorAll('#rzmodal [data-ivpkq]')].filter(function(x){return !x.checked;})[0];
       if(!cb)bad.push('從題庫加題沒有可以勾的題');
       else{var qid=cb.getAttribute('data-ivpkq'); cb.click(); await T.until(function(){return cnt()===n0+1;},5000);
         if(cnt()!==n0+1)bad.push('勾了一題,這場的題數沒變('+n0+'→'+cnt()+')');
         var cb2=document.querySelector('#rzmodal [data-ivpkq="'+qid+'"]'); if(cb2){cb2.click(); await T.until(function(){return cnt()===n0;},5000);}
         if(cnt()!==n0)bad.push('取消勾選沒回到原本('+n0+'→'+cnt()+')');}
       var x=document.querySelector('#rzmodal .rzm-x'); if(x)x.click(); await T.idle();}
     var back=document.querySelector('#app [data-ivopen=""]'); if(back){back.click(); await T.idle();}
   }else bad.push('面試準備那頁沒有任何一場可以點進去驗');
   // 題庫:流水線四站、預設收起,題數加總 = 題目數(頁籤重畫過,要重新抓)
   document.querySelector('#app [data-ivview="bank"]').click(); await T.idle();
   var rows=[...document.querySelectorAll('#app details.ivrow[data-iv]')];
   if(!rows.length)return bad.concat('題庫那頁沒有題目').join('；');
   var sts=[...document.querySelectorAll('#app details.ivstage')];
   if(sts.length!==4)bad.push('題庫流水線應該是 4 站,現在 '+sts.length+' 站');
   var sum=sts.reduce(function(n,d){return n+(parseInt(((d.querySelector('summary .n')||{}).textContent||'0'),10)||0);},0);
   if(sum!==rows.length)bad.push('每一站的題數加起來是 '+sum+',頁上有 '+rows.length+' 題');
   if(sts.some(function(d){return d.open;})||rows.some(function(r){return r.open;}))bad.push('一進來就有東西是開著的');
   // 題目那一行只准有:在哪一站、多長、「用在 N 場」「考過」「追問 N」。不准掛任何公司名(公司多了一行會掛滿,在別家底下也看不懂)
   var odd=rows.filter(function(r){return [...r.querySelectorAll(':scope>summary .iv-meta>*')].some(function(c){
     return !(c.classList.contains('iv-st')||c.classList.contains('iv-dur')||(c.classList.contains('iv-for')&&/^(用在 [0-9]+ 場|考過|追問 [0-9]+ · ([0-9]+ 題還沒定案|都定案))$/.test(c.textContent.trim())));});});
   if(odd.length)bad.push('題庫裡有 '+odd.length+' 題那一行掛著站、長度、用在幾場、考過、追問以外的標籤');
   // 題庫裡的追問各自一行,點開要看得出是哪一題的追問
   if(document.querySelector('#app .iv-kids'))bad.push('題庫裡追問又收進原題(題庫一題一行,每一題算在自己那一站)');
   // 題庫裡追問不收進原題,原題那一行照題庫裡所有掛它的追問算還有幾題沒定案
   rows.forEach(function(r){var q=r.getAttribute('data-iv'), ks=rows.filter(function(x){return x.getAttribute('data-ivpa')===q;});
     var want=ks.filter(function(x){return !x.querySelector(':scope>summary .iv-st.st-final');}).length, c=r.querySelector(':scope>summary [data-ivpend]');
     if(ks.length&&(!c||+c.getAttribute('data-ivpend')!==want))bad.push('題庫裡 '+q+' 的追問有 '+want+' 題沒定案,那一行寫「'+(c?c.textContent:'沒寫')+'」');
     if(!ks.length&&c)bad.push('題庫裡 '+q+' 沒有追問,那一行卻寫了追問');});
   kidIds.forEach(function(q){var r=document.querySelector('#app details.ivrow[data-iv="'+q+'"] .iv-up');
     if(!r||r.textContent.indexOf('追問自')<0)bad.push('題庫裡 '+q+' 是追問,點開沒標是哪一題的追問');});
   // 題目那一行的狀態點了就能改:開四站選單、選了那顆跟著變、那一題不會因為點狀態就展開;改回原本
   var sb=document.querySelector('#app details.ivrow [data-ivstage]');
   if(!sb)bad.push('題目那一行沒有可以點的狀態');
   else{var sid=sb.getAttribute('data-ivstage'), row=sb.closest('details'), t0=sb.textContent; sb.click(); await T.idle();
     // 手機點選單外面的空白處只有 pointerdown,沒有 click:也要關
     document.getElementById('app').dispatchEvent(new PointerEvent('pointerdown',{bubbles:true}));
     if(document.getElementById('ivstmenu'))bad.push('狀態選單開著,手指碰外面關不掉');
     sb.click(); await T.idle();
     var opts=[...document.querySelectorAll('#ivstmenu [data-ivst-set]:not([disabled]):not(.on)')];
     if(row.open)bad.push('點狀態把那一題展開了');
     if(!opts.length)bad.push('點狀態沒有跳出可以選的站');
     else{var orig=document.querySelector('#ivstmenu .ctlopt.on'), back=orig&&orig.getAttribute('data-ivst-set'); opts[0].click();
       await T.until(function(){var x=document.querySelector('#app [data-ivstage="'+sid+'"]'); return x&&x.textContent!==t0;},5000);
       var s2=document.querySelector('#app [data-ivstage="'+sid+'"]'); if(!s2||s2.textContent===t0)bad.push('選了別的站,狀態沒變');
       if(s2&&back){s2.click(); await T.idle(); var o=document.querySelector('#ivstmenu [data-ivst-set="'+back+'"]'); if(o){o.click();
         await T.until(function(){var x=document.querySelector('#app [data-ivstage="'+sid+'"]'); return x&&x.textContent===t0;},5000);}}}}
   rows=[...document.querySelectorAll('#app details.ivrow[data-iv]')];   // 改狀態會重畫,下面要用新的
   var r0=rows.filter(function(x){return x.querySelector('[data-ivpk="-1"]');})[0]||rows.filter(function(x){return x.querySelector('.iv-seg');})[0];
   if(!r0)return bad.concat('沒有任何一題有逐字稿').join('；');
   var vr0=rows.filter(function(x){return x.querySelector('.iv-pick')&&!x.querySelector('[data-ivpk="-1"]');})[0];
   // 資料版本一變,背景同步就整頁重畫:每次等完都照題號重新找那一題,不拿重畫前的舊元素
   function ivRow(q){return q&&document.querySelector('#app details.ivrow[data-iv="'+q+'"]');}
   var rid=r0.getAttribute('data-iv'), vid=vr0&&vr0.getAttribute('data-iv');
   function r(){return ivRow(rid);} function stg(){return r().closest('details.ivstage');}
   if(stg()&&!stg().open){stg().querySelector('summary').click(); await T.idle();}
   r().querySelector('summary').click(); await T.idle();
   var all=r().querySelectorAll('.iv-seg:not(.off)').length;
   if(!all)bad.push('點開沒有逐字稿');
   T.press('[data-ivpk="0"]',r()); await T.idle();
   var n=r().querySelectorAll('.iv-seg:not(.off)').length;
   if(!(n>0&&n<all))bad.push('點子題之後段落沒變少('+all+'→'+n+')');
   T.press('[data-ivpk="-1"]',r()); await T.idle();
   if(r().querySelectorAll('.iv-seg:not(.off)').length!==all)bad.push('按「全部」沒回到全部段落');
   // 好幾版的稿子(60/90/180):一次只顯示一版,點另一版就換
   if(!vid)bad.push('沒有一題是好幾版的稿子,這段沒驗到');
   else{var vs=ivRow(vid).querySelectorAll('.iv-say .iv-script').length; if(vs!==1)bad.push('好幾版的稿子一次顯示了 '+vs+' 版');
     var before=ivRow(vid).querySelector('.iv-say').textContent;
     T.press('[data-ivpk="1"]',ivRow(vid)); await T.idle(); if(ivRow(vid).querySelector('.iv-say').textContent===before)bad.push('點另一版,稿子沒換');}
   r().querySelector('[data-ivread]').click(); await T.idle();
   var ov=document.getElementById('rzmodal');
   if(!ov||ov.style.display!=='flex'||!ov.querySelector('.rd-doc .iv-seg'))bad.push('大字讀稿沒打開');
   else{ov.querySelector('.rzm-x').click(); await T.idle(); if(ov.style.display!=='none')bad.push('大字讀稿關不掉');}
   if(r().open)r().querySelector('summary').click();
   if(stg()&&stg().open)stg().querySelector('summary').click();
   // 題目列上不准出現內部題號(使用者看不懂的代號)。
   var ids=rows.map(function(x){return x.querySelector('summary');}).filter(function(x){
     return /(^|[\\s(（])(AI-\\d+|[QFCG]\\d{1,2})(?=[\\s)）]|$)/.test(x.textContent);});
   if(ids.length)bad.push('題目列上還看得到內部題號('+ids.length+' 題)');
   document.querySelectorAll('[data-tab]')[0].click();
   return bad.join('；');
 """, 'bank_scripts', {'fresh_page': True}),
 ('面試:題目設成共有就每一場都有、不複製;只改這一場不動共有版,還原回得去;共有那一頁和備忘預覽打得開',"""
   var t=document.querySelector('[data-tab="iv"]'); if(!t)return '沒有 🎤 面試準備那一籤';
   t.click(); await T.idle();
   var bad=[], tabIv=document.querySelector('#app [data-ivview="iv"]'); if(tabIv){tabIv.click(); await T.idle();}
   var jr=document.querySelector('#app .iv-jrow'); if(!jr)return '沒有任何一場面試可以點';
   jr.click(); await T.idle();
   var job=(document.querySelector('#app [data-ivsheet]')||{getAttribute:function(){return '';}}).getAttribute('data-ivsheet');
   T.press('#app [data-ivsheet]'); await T.until(function(){return document.querySelector('#rzmodal .rzm-box');},5000);
   await T.until(function(){return document.querySelector('#rzmodal iframe, #rzmodal a[download], #rzmodal .iv-sheet-err');},30000);
   var se=document.querySelector('#rzmodal .iv-sheet-err');
   if(se||!document.querySelector('#rzmodal iframe, #rzmodal a[download]'))bad.push('面試備忘預覽沒有 PDF'+(se?':'+se.textContent:''));
   var sx=document.querySelector('#rzmodal .rzm-x'); if(sx){sx.click(); await T.idle();}
   var sb=document.querySelector('#app [data-ivshare][data-ivshareto="1"]'); if(!sb)return bad.concat('這場沒有可以設成共有的題').join('；');
   var q=sb.getAttribute('data-ivshare'), rows=function(){return document.querySelectorAll('#app details.ivrow[data-iv="'+q+'"]').length;};
   var n0=rows(); T.press('#app [data-ivshare="'+q+'"][data-ivshareto="1"]');
   await T.until(function(){return document.querySelector('#app .iv-sharedgrp details.ivrow[data-iv="'+q+'"]');},5000);
   if(!document.querySelector('#app .iv-sharedgrp details.ivrow[data-iv="'+q+'"]'))bad.push('設成共有,那一題沒到共有區');
   if(rows()!==n0)bad.push('設成共有之後同一題在這場出現 '+rows()+' 次(應該 '+n0+',不複製)');
   // 只改這一場:存了之後這場是新字,共有版的字沒變;還原回得去
   var orig=(await fetch('/api/bank/form?id='+encodeURIComponent(q)).then(function(r){return r.json();})).form.script;
   T.press('#app [data-ivvar="'+q+'"]'); await T.until(function(){return document.querySelector('#rzmodal [data-ivvbox]')&&document.getElementById('ivv-script');},5000);
   document.getElementById('ivv-script').value=orig+' 板子檢查:只改這一場';
   document.getElementById('ivv-ref').value='板子檢查:這場的準備材料';
   T.press('#rzmodal [data-ivvsave]');
   await T.until(function(){return document.querySelector('#app details.ivrow[data-iv="'+q+'"] .iv-for.ov');},5000);
   if(!document.querySelector('#app details.ivrow[data-iv="'+q+'"] .iv-for.ov'))bad.push('存了這場版,那一題沒標「這場版」');
   var base=(await fetch('/api/bank/form?id='+encodeURIComponent(q)).then(function(r){return r.json();})).form.script;
   var mine=(await fetch('/api/bank/form?id='+encodeURIComponent(q)+'&job='+encodeURIComponent(job)).then(function(r){return r.json();})).form.script;
   if(base!==orig)bad.push('只改這一場,共有版的字也被改了');
   if(mine.indexOf('板子檢查:只改這一場')<0)bad.push('這場看到的不是這場版');
   if(document.querySelector('#app details.ivrow[data-iv="'+q+'"]').textContent.indexOf('板子檢查:這場的準備材料')<0)bad.push('這場的準備材料沒換成這場版');
   T.press('#app [data-ivvarclr="'+q+'"]');
   await T.until(function(){return !document.querySelector('#app details.ivrow[data-iv="'+q+'"] .iv-for.ov');},5000);
   if(document.querySelector('#app details.ivrow[data-iv="'+q+'"] .iv-for.ov'))bad.push('還原成共有版之後還標著這場版');
   var ub=document.querySelector('#snack.on .snack-undo'); if(!ub)bad.push('還原成共有版沒有復原');
   else{ub.click(); await T.until(function(){return document.querySelector('#app details.ivrow[data-iv="'+q+'"] .iv-for.ov');},5000);
     if(!document.querySelector('#app details.ivrow[data-iv="'+q+'"] .iv-for.ov'))bad.push('復原之後這場版沒回來');
     T.press('#app [data-ivvarclr="'+q+'"]'); await T.until(function(){return !document.querySelector('#app details.ivrow[data-iv="'+q+'"] .iv-for.ov');},5000);}
   // 共有那一頁:挑選框開得起來;取消共有回到原本
   T.press('#app [data-ivshpick]'); await T.until(function(){return document.querySelector('#rzmodal [data-ivshbox]');},5000);
   if(!document.querySelector('#rzmodal [data-ivshbox]'))bad.push('「加入共有」沒開出挑選框');
   var px=document.querySelector('#rzmodal .rzm-x'); if(px){px.click(); await T.idle();}
   T.press('#app [data-ivshare="'+q+'"][data-ivshareto="0"]');
   await T.until(function(){return !document.querySelector('#app .iv-sharedgrp details.ivrow[data-iv="'+q+'"]');},5000);
   if(document.querySelector('#app .iv-sharedgrp details.ivrow[data-iv="'+q+'"]'))bad.push('取消共有,那一題還在共有區');
   if(rows()!==n0)bad.push('取消共有之後這場的題數變了');
   document.querySelector('#tabs [data-tab="none"]').click(); await T.idle();   // 下一條從新職缺出發
   return bad.join('；');
 """),
 # 「留在原地」只對心情標記成立。他按了加入準備,卡片就該離開待評估——
 # 漏掉這半條的時候,他在待評估頁上看到一張掛著「正在準備履歷」的卡,
 # 以為沒生效又按一次。這裡兩半一起驗。
 ('新職缺卡還沒表態:第一層只有表態那一排,送去準備與外部送出在 ⋯;按「我已在外部送出…」才攤開挑履歷那一塊(#807 第 5 點)',"""
   document.querySelector('[data-tab="none"]').click(); await T.idle();
   var h=document.querySelectorAll('#app .cohead')[0]; if(h&&!h.parentNode.open)h.click(); await T.idle();
   var card=[...document.querySelectorAll('#app article[data-fid]')].filter(function(a){return !a.querySelector('.fb-b.on');})[0];
   if(!card)return '找不到還沒表態的卡';
   var bad=[], fid=card.getAttribute('data-fid');
   if(card.querySelector('.sr-l button'))bad.push('還沒表態的卡第一層還有別的按鈕:'+card.querySelector('.sr-l button').textContent.trim());
   var more=card.querySelector('.sr-r');
   if(!more||!more.querySelector('[data-adv="prep"]'))bad.push('⋯ 裡沒有「送去準備履歷」');
   var sn=card.querySelector('details.sentnow');
   if(sn&&!sn.hidden)bad.push('還沒按,挑履歷那一塊就攤在卡上');
   T.press('[data-sentopen]',card); await T.idle();
   var again=document.querySelector('#app article[data-fid="'+CSS.escape(fid)+'"]');
   var opened=again&&again.querySelector('details.sentnow');
   if(!opened||opened.hidden||!opened.open||!opened.querySelector('[data-adv="sent"]'))bad.push('按了「我已在外部送出…」沒有攤開挑履歷與送出鈕');
   return bad.join('；');
 """),
 ('標完心情卡片留在原地,按了加入準備就離開',"""
   document.querySelector('[data-tab="none"]').click(); await T.idle();
   var h=document.querySelectorAll('#app .cohead')[0]; if(h)h.click();
   var card=document.querySelector('#app article[data-fid]'); if(!card)return '找不到卡片';
   var fid=card.getAttribute('data-fid');
   var like=[...card.querySelectorAll('.fb-b')].filter(function(b){return b.getAttribute('data-s')==='like';})[0];
   if(!like)return '找不到喜歡鈕';
   like.click();
   var again=document.querySelector('article[data-fid=\"'+CSS.escape(fid)+'\"]');
   var bad=[];
   if(!again)bad.push('標完卡片就消失了(下一步在同一張卡上,不該讓他再找一次)');
   else{
     if(!again.querySelector('.fb-b.like.on')&&!again.querySelector('.sent-badge'))bad.push('看不出已經標過');
     if(!again.querySelector('[data-adv=\"prep\"]'))bad.push('卡上沒有下一步(加入準備)');
     // 同一張卡上按加入準備:這一下要真的讓它離開這一頁
     var add=again.querySelector('[data-adv=\"prep\"]');
     if(add){
       add.click();
       if(document.querySelector('#app article[data-fid=\"'+CSS.escape(fid)+'\"]'))
         bad.push('按了加入準備還留在待評估(他會以為沒生效又按一次)');
       var back=document.querySelector('[data-tab=\"prep\"]'); if(back)back.click();
       var hs=[...document.querySelectorAll('#app .cohead')];
       for(var i=0;i<hs.length;i++){hs[i].click();
         var c2=document.querySelector('#app article[data-fid=\"'+CSS.escape(fid)+'\"]');
         if(c2){var b2=c2.querySelector('.stage-b.back'); if(b2)b2.click(); break;}
         hs[i].click();}
       var n=document.querySelector('[data-tab=\"none\"]'); if(n)n.click();
     }
     var h2=document.querySelectorAll('#app .cohead')[0]; if(h2&&!h2.parentNode.open)h2.click();
     var back2=document.querySelector('#app article[data-fid=\"'+CSS.escape(fid)+'\"]');
     var off=back2&&[...back2.querySelectorAll('.fb-b')].filter(function(b){return b.getAttribute('data-s')==='like';})[0];
     if(off)off.click();   // 再按一次取消,還原
   }
   return bad.join('；');
 """),
 ('破壞性動作做完就地可復原',"""
   document.querySelector('[data-tab="none"]').click(); await T.idle();
   var h=document.querySelectorAll('#app .cohead')[0]; if(!h)return '看板上沒有公司列';
   h.click();
   var card=document.querySelector('#app article[data-fid]'); if(!card){h.click();return '展開公司列沒有卡';}
   var rm=card.querySelector('[data-rm]'); if(!rm){h.click();return '找不到移除鈕';}
   var s0=document.getElementById('snack'); if(s0)s0.className='';
   rm.click(); await T.frame(); await T.idle();   // 按下去等後台回話(#343)
   var s=document.getElementById('snack');
   var ok=s&&s.className==='on'&&/已移到/.test(s.textContent)&&s.querySelector('.snack-undo');
   if(ok){s.querySelector('.snack-undo').click(); await T.frame(); await T.idle();}
   return ok?'':'移除後沒有就地可復原的提示';
 """),
 ('設定頁全部同步按鈕會啟動背景工作並回報結果',"""
   var tab=document.querySelector('[data-tab="cfg"]'); if(!tab)return '沒有設定頁';
   tab.click(); await T.until(function(){return document.querySelector('[data-cfsync]');},15000);
   var button=document.querySelector('[data-cfsync]'); if(!button)return '沒有全部同步按鈕';
   var selectors=[...document.querySelectorAll('[data-cfsync]')].map(function(b){
     try{return {button:b,args:JSON.parse(b.getAttribute('data-cfsync')||'{}')};}catch(_e){return {button:b,args:null};}
   });
   var single=selectors.find(function(x){return x.args&&x.args.platform==='board-check.example';});
   if(!single)return '履歷列沒有單份同步按鈕';
   if(single.args.lang!=='zh'||single.args.variant!=='board-check')return '單份同步按鈕選錯履歷';
   var realFetch=window.fetch, selected=null;
   window.fetch=function(url,options){
     if(String(url)==='/api/run/sync'){
       selected=JSON.parse((options||{}).body||'{}');
       return Promise.resolve({ok:true,json:function(){return Promise.resolve({phase:'nothing',running:false});}});
     }
     return realFetch.apply(this,arguments);
   };
   single.button.click(); await T.frame(); await T.idle(); window.fetch=realFetch;
   if(!selected||selected.platform!=='board-check.example'||selected.lang!=='zh'||selected.variant!=='board-check')
     return '單份同步沒有送出正確的履歷選擇';
   button=[...document.querySelectorAll('[data-cfsync]')].find(function(b){
     try{return !Object.keys(JSON.parse(b.getAttribute('data-cfsync')||'{}')).length;}catch(_e){return false;}
   });
   if(!button)return '找不到全部同步按鈕';
   var before=await fetch('/api/rev').then(function(x){return x.json();});
   var old=(before.sync||{}).t0||0;
   button.click();
   var result=await T.until(async function(){var r=await fetch('/api/rev').then(function(x){return x.json();});
     return r.sync&&r.sync.t0>old&&['done','nothing','incomplete'].indexOf(r.sync.phase)>=0?r.sync:null;},15000);
   if(document.querySelector('[data-tab="none"]'))document.querySelector('[data-tab="none"]').click();
   return result&&result.msg?'':'全部同步沒有背景結果';
 """,'sync_review',{'fresh_page': True}),
]

# ---- 存檔這條路:每一條都是他先撞到才發現、而且會安靜掉資料的 bug ----
# 這幾條要等真的存完才驗得出來,所以是 async;驗的是伺服器上實際存了什麼,不是畫面長怎樣。
# 瀏覽器在背景沒有焦點(focus()/blur() 不會發事件),離開輸入框一律自己送 focusout。
# 無障礙檢查用業界標準的 axe-core(不自己寫「每一格有沒有標籤」):固定版本、核對 sha256,下載一次放快取。
AXE_VERSION, AXE_SHA256 = '4.13.0', 'c24f097bd2f451d4f933e8bc7d8d539f8672a2ebcb5cc9f9f3eec8ca9470a0c1'


def axe_source():
    """固定版本的 axe-core 原始碼。快取讀取核對 sha256,下載後用同資料夾唯一暫存檔再換名。"""
    import hashlib, urllib.request
    path = os.path.expanduser(f'~/.cache/jobsalvo/axe-{AXE_VERSION}.min.js')
    def pinned(data):
        return hashlib.sha256(data).hexdigest() == AXE_SHA256
    data = b''
    if os.path.isfile(path):
        with open(path, 'rb') as f:
            data = f.read()
    if not pinned(data):
        data = urllib.request.urlopen(f'https://cdn.jsdelivr.net/npm/axe-core@{AXE_VERSION}/axe.min.js', timeout=60).read()
        if not pinned(data):
            raise RuntimeError('下載的 axe-core 跟固定的版本對不上,不用它')
        os.makedirs(os.path.dirname(path), exist_ok=True)
        tmp = tempfile.NamedTemporaryFile(dir=os.path.dirname(path), delete=False)
        try:
            with tmp:
                tmp.write(data)
            os.replace(tmp.name, path)
        finally:
            if os.path.exists(tmp.name):
                os.unlink(tmp.name)
    return data.decode('utf-8')


HELPERS=r"""
(function(){
// 檢查裡不准乾等固定秒數(#407 R10):等條件(T.until)、等頁面安靜(T.idle:存檔回話、請求都回來了),
// 要證明「一段時間內都沒發生」(8 秒反悔期)用 T.stays。只有這三支自己輪詢時用 tick。
function tick(ms){return new Promise(function(r){setTimeout(r,ms);});}
window.T={
  state:function(){return fetch('/api/state',{cache:'no-store'}).then(function(r){return r.json();});},
  card:function(fid){return document.querySelector('#app article[data-fid="'+CSS.escape(fid)+'"]');},
  // 找工作區第一家公司展開,回傳第 n 張卡
  open:function(n){n=n||0; var hs=document.querySelectorAll('#app .cohead');
    for(var i=0;i<hs.length&&document.querySelectorAll('#app article[data-fid]').length<=n;i++)
      if(!hs[i].parentNode.open)hs[i].click();
    return document.querySelectorAll('#app article[data-fid]')[n]||null;},
  type:function(el,v){el.value=v; el.dispatchEvent(new Event('input',{bubbles:true}));},
  leave:function(el){el.dispatchEvent(new FocusEvent('focusout',{bubbles:true}));},
  mood:function(fid,s){var b=T.card(fid)&&T.card(fid).querySelector('.fb-b[data-s="'+s+'"]'); if(b)b.click(); return !!b;},
  snack:function(){var s=document.getElementById('snack'); return s&&s.className==='on'?s.textContent:'';},
  // 把某張卡的心情設回原本的值(測完要還原,後面幾條還要用)
  restore:async function(fid,s0){
    var now=((await T.state())[fid]||{}).s||'';
    if(now!==s0){ if(s0)T.mood(fid,s0); else if(now)T.mood(fid,now); await T.idle();} },
  sync:function(){document.dispatchEvent(new Event('visibilitychange'));},
  // 等條件成立,不等固定秒數:機器忙的時候固定秒數等不到(整批誤報),閒的時候又白等。
  until:async function(fn,ms){var t=Date.now(); ms=ms||8000;
    while(true){var v=await fn(); if(v)return v; if(Date.now()-t>=ms)return v; await tick(100);}},
  // 畫面畫完下一格(只動畫面、不存檔的那幾下用:展開、切分頁)
  frame:function(){return new Promise(function(r){requestAnimationFrame(function(){setTimeout(r,0);});});},
  // 這段時間裡條件一直成立(例如按了復原之後 9 秒都沒送出):一不成立就回 false
  stays:async function(fn,ms){var t=Date.now(); while(Date.now()-t<ms){if(!await fn())return false; await tick(200);} return !!(await fn());},
  // 等頁面安靜:沒有還在路上的請求、看板沒有排著或正在送的存檔,連續 0.3 秒。
  // 取代「按下去 → 等 1.6 秒 → 看伺服器」:存完就往下走,存得慢就多等(最多 ms)。
  idle:async function(ms){var t=Date.now(), quiet=0; ms=ms||15000;
    while(Date.now()-t<ms){
      var now=Date.now(), live=Object.keys(window.__bcInflight||{}).some(function(k){return now-window.__bcInflight[k]<10000;});
      var busy=live||!!(window.__jobsalvoSaveBusy&&window.__jobsalvoSaveBusy());
      quiet=busy?0:quiet+1; if(quiet>=3)return true; await tick(100);}
    return false;},
  // 跟伺服器對一次:先等存檔送完(存檔中的頁面不會去拿),再叫它拿,等拿完。
  resync:async function(){await T.idle(); T.sync(); await T.idle();},
  // 把伺服器版本改成新的一版,供兩條未存修改檢查共用同一個 /api/rev 攔截。
  changedServerVersion:function(){var original=window.fetch, probe={calls:0};
    window.fetch=function(url,options){
      if(String(url).split('?')[0]!=='/api/rev')return original.apply(this,arguments);
      probe.calls++;
      return original.apply(this,arguments).then(async function(response){
        var data=await response.json(); data.server_version=(data.server_version||'v')+'-changed';
        return new Response(JSON.stringify(data),{status:200,headers:{'Content-Type':'application/json'}});
      });};
    probe.restore=function(){window.fetch=original;}; return probe;},
  // 每一串檢查開頭:看板資料已經換回示範那份,上一串在設定頁沒存的改動也一起丟掉(不然切分頁會先跳「沒存就切走」的對話框)。
  // 畫面也回到剛打開的樣子:停在首頁那一籤、上一串的訊息條收掉(不然下一串在沒有卡的分頁找卡、讀到上一串的訊息)
  clean:async function(){var m=document.querySelector('#rzmodal [data-cfleave="stay"]'); if(m)m.click();
    var d=document.getElementById('cfg-discard'); if(d&&!d.hidden){d.click(); await T.until(function(){var x=document.getElementById('cfg-discard'); return !x||x.hidden;},5000);}
    var home=document.querySelector('[data-tab="none"]:not(.on)'), sn=document.getElementById('snack'); if(home)home.click(); if(sn)sn.className='';},
  // 按一顆按鈕:找不到就丟錯(這一條檢查失敗),不准略過(#407 R10)。tools/board_check 的覆蓋清單看的就是 T.press 按了哪幾種
  press:function(sel,root){var b=(root||document).querySelector(sel); if(!b)throw new Error('找不到按鈕 '+sel);
    if(b.disabled)throw new Error('按鈕停用中 '+sel+'('+(b.title||'')+')'); b.click(); return b;},
  // 不該出現的東西(已經拿掉的按鈕):覆蓋清單不要求看板還有它
  absent:function(sel,root){return !(root||document).querySelector(sel);},
  // 跟看板同一條路送指令({u, ev?, data?, set?}),回 {rejected, cards, undo}
  save:async function(cmds){var r=await fetch('/api/save',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({cmds:cmds})});
    return (await r.json())||{};},
  // 把一份標記改回某個樣子(測完還原用):狀態表管的那幾欄改不到,只有事件改得了
  put:async function(u,v){var cur=(await T.state())[u], K={__ans__:'k',__inbox__:'id',__notes__:'id'}[u], set={};
    function f(x){if(K&&Array.isArray(x)){var o={}; x.forEach(function(i){o[i[K]]=i;}); return o;}
      return x&&typeof x==='object'&&!Array.isArray(x)?x:(x==null?{}:{'*':x});}
    var a=f(cur), b=f(v); Object.keys(Object.assign({},a,b)).forEach(function(k){set[k]=b[k]===undefined?null:b[k];});
    return T.save([{u:u,set:set}]);},
  // 投遞狀態只能靠事件改:照狀態表送一串事件給伺服器,回傳被擋下的那幾個
  ds:async function(id,evs){return (await T.save(evs.map(function(e){return {u:id,ev:e[0],data:e[1]||{}};}))).rejected||[];}
};
})();
// 記還在路上的請求(T.idle 用)。檢查裡自己包 fetch 再還原時,還原回來的就是這一層。
// 超過 10 秒還沒回來的不算(例如截圖那種慢請求),免得 T.idle 為它一直等到上限。
if(!window.__bcFetchWrapped){window.__bcFetchWrapped=true; window.__bcInflight={}; var __bcN=0;
  var __bcFetch=window.fetch;
  window.fetch=function(){var id=++__bcN; window.__bcInflight[id]=Date.now(); var p=__bcFetch.apply(this,arguments);
    var end=function(){delete window.__bcInflight[id];}; p.then(end,end); return p;};}
function FB0(){return JSON.parse(document.getElementById('data-fb').textContent||'{}');}
window.FB0=FB0;
"""

SAVE_CHECKS: list[tuple] = [
 ('改了會自己存,不用按',"""
   var c=T.open(); if(!c)return '找不到卡片';
   var fid=c.getAttribute('data-fid'), s0=((await T.state())[fid]||{}).s||'';
   var want=s0==='grow'?'meh':'grow';
   T.mood(fid,want); await T.idle();
   var got=((await T.state())[fid]||{}).s||'';
   await T.restore(fid,s0);
   return got===want?'':'按了 1.6 秒後伺服器上還是「'+got+'」';
 """),
 ('送出途中又打的字不會被當成已存',"""
   var c=T.open(); if(!c)return '找不到卡片';
   var fid=c.getAttribute('data-fid'), ta=c.querySelector('.fb-t'), orig=ta.value;
   // 攔住送出:存檔請求一發出去就接著打字。不管存檔是誰觸發的(離開輸入框或計時器),
   // 後面那幾個字一定是在送出途中打的,回應還沒回來。
   var of=window.fetch, typed=false;
   window.fetch=function(u){var p=of.apply(this,arguments);
     if(!typed&&String(u).indexOf('/api/save')>=0){typed=true; T.type(ta,orig+'甲乙丙');}
     return p;};
   T.type(ta,orig+'甲'); T.leave(ta);
   await T.until(async function(){return (((await T.state())[fid]||{}).n||'')===orig+'甲乙丙';},15000);
   await T.idle(); window.fetch=of;
   var n=((await T.state())[fid]||{}).n||'';
   var t2=T.card(fid).querySelector('.fb-t'); T.type(t2,orig); T.leave(t2); await T.idle();
   return n===orig+'甲乙丙'?'':'伺服器上停在「'+n.slice(-4)+'」,送出途中打的字沒送出去';
 """),
 ('「我的想法」連存兩次都存得進去',"""
   var add=document.getElementById('note-add'); if(!add)return '找不到新增想法';
   add.click();
   var ts=document.querySelectorAll('#notes .note-t'), t=ts[ts.length-1], bad=[];
   function has(x){return T.state().then(function(s){return (s['__notes__']||[]).some(function(n){return n.t===x;});});}
   // 「馬上存」看的是離開輸入框當下有沒有送出存檔(不是等 2 秒的計時器),不看伺服器多快回:
   // 機器忙的時候伺服器慢,以前用「1.9 秒內伺服器上看得到」會誤報。
   var of=window.fetch, sentAt=0, t0;
   window.fetch=function(u){if(!sentAt&&String(u).indexOf('/api/save')>=0)sentAt=Date.now(); return of.apply(this,arguments);};
   try{T.type(t,'測試第一次'); t0=Date.now(); T.leave(t); await T.until(function(){return sentAt;},1500);}
   finally{window.fetch=of;}
   if(!sentAt||sentAt-t0>1000)bad.push('離開輸入框沒有馬上存(要乾等計時器)');
   await T.idle();
   if(!(await has('測試第一次')))bad.push('第一次存的沒進伺服器');
   await T.idle();
   T.type(t,'測試第二次'); T.leave(t); await T.idle();
   if(!(await has('測試第二次')))bad.push('第二次存的沒進伺服器'+(T.snack()?'(跳了:'+T.snack()+')':''));
   var d=t.closest('.note-card').querySelector('.note-del'); if(d)d.click(); await T.idle();
   return bad.join('；');
 """),
 ('別的裝置先改了同一張的別一格:兩邊改的都留下,同一批其他改動照存(只送改過的那幾格)',"""
   var A=T.open(0).getAttribute('data-fid'), B=T.open(1).getAttribute('data-fid');
   var st=await T.state(), a0=st[A]||null, b0=st[B]||null;
   await T.save([{u:A,set:{n:'別台手機寫的'}}]);
   var sa=(a0||{}).s||'', sb=(b0||{}).s||'';
   T.mood(A,sa==='grow'?'meh':'grow'); T.mood(B,sb==='grow'?'meh':'grow');   // 同一批送出
   await T.idle();
   var st2=await T.state(), bad=[];
   if(((st2[A]||{}).n||'')!=='別台手機寫的')bad.push('別台寫的心得被蓋掉了');
   if(((st2[A]||{}).s||'')!==(sa==='grow'?'meh':'grow'))bad.push('這台改的心情被丟掉了');
   if(((st2[B]||{}).s||'')!==(sb==='grow'?'meh':'grow'))bad.push('同一批另一張沒存進去');
   var ta=T.card(A).querySelector('.fb-t');
   if(ta.value!=='別台手機寫的')bad.push('存好之後畫面上還是舊的心得');
   await T.put(A,a0); await T.put(B,b0); await T.resync();
   return bad.join('；');
 """),
 ('這台存過的那一格,別的裝置又改回原樣:這台跟著變回去',"""
   var A=T.open(0).getAttribute('data-fid'), a0=(await T.state())[A]||null, bad=[];
   function rev(){return fetch('/api/rev').then(function(r){return r.json();}).then(function(v){return v.rev;});}
   var r0=await rev(), ta=T.card(A).querySelector('.fb-t');
   T.type(ta,'這台打的字'); T.leave(ta); await T.idle();
   if(((await T.state())[A]||{}).n!=='這台打的字')return '這台打的字沒存進去';
   await T.put(A,a0);
   // 版本號是內容指紋:改回原樣就跟這台存之前同號,這條考的就是這種情況
   var r1=await rev(); if(r1!==r0)return '劇本沒湊出來:改回原樣後版本號 '+r0+' → '+r1+',要換一種改回去的方式';
   await T.resync();
   if((FB0()[A]||{}).n!==(a0||{}).n)bad.push('別台改回原樣,這台還留著自己存過的字(以為已經是最新的)');
   if(T.card(A).querySelector('.fb-t').value!==((a0||{}).n||''))bad.push('畫面上還是這台存過的字');
   return bad.join('；');
 """),
 ('別的裝置改了同一格:留這台打的字,告訴他,按復原換回那邊的',"""
   var A=T.open(0).getAttribute('data-fid'), a0=(await T.state())[A]||null, bad=[];
   // 這個分頁還不知道別台改過(輪詢剛好跟上的話它就知道了,那不是撞到):這段時間輪詢一律連不上。
   // 不能改回傳一份舊版本號:自動流程會在背景寫看板,版本號跟這一頁手上的對不上,它照樣去拿新的標記(#725)
   await T.idle(); var of=window.fetch;
   window.fetch=function(u){return String(u).indexOf('/api/rev')===0?Promise.reject(new Error('檢查用:輪詢連不上')):of.apply(this,arguments);};
   try{
     await T.save([{u:A,set:{n:'別台手機寫的'}}]);
     T.type(T.card(A).querySelector('.fb-t'),'這台打的字'); T.leave(T.card(A).querySelector('.fb-t'));
     var u=await T.until(function(){return /也改了同一格/.test(T.snack())&&document.querySelector('#snack.on .snack-undo');},15000);
     await T.idle();
   }finally{window.fetch=of;}
   if(((await T.state())[A]||{}).n!=='這台打的字')bad.push('這台打的字沒存進去');
   if(!u)bad.push('撞到同一格沒告訴他、也沒有復原');
   else{u.click();
     await T.until(async function(){return ((await T.state())[A]||{}).n==='別台手機寫的';},15000);
     await T.idle();
     if(((await T.state())[A]||{}).n!=='別台手機寫的')bad.push('按復原沒換回別台寫的');
     if(T.card(A).querySelector('.fb-t').value!=='別台手機寫的')bad.push('按復原後畫面上還是這台的字');}
   await T.put(A,a0); await T.resync();
   return bad.join('；');
 """),
 ('外部程式改了看板檔,開著的頁面自己跟上',"""
   T.sync(); await T.until(function(){return (FB0()[P.fid]||{}).s==='grow';});
   var s=(FB0()[P.fid]||{}).s||'';
   return s==='grow'?'':'檔案已經改了,頁面還是「'+s+'」(要他自己重整才看得到)';
 """, 'external_write'),
]

# ---- 已投遞之後的結果 ----
OUTCOME_CHECKS: list[tuple] = [
 ('已投遞記結果:卡片不動、統計跟著變、可以復原',"""
   var t=document.querySelector('[data-tab="sent"]'); if(!t)return '沒有已投遞分頁'; t.click();
   var c=T.open(); if(!c)return '已投遞分頁沒有卡';
   var fid=c.getAttribute('data-fid'), y0=c.getBoundingClientRect().top, bad=[];
   var f0=(await T.state())[fid]||{};
   function sum(){var s=document.querySelector('#funnel .fn-sum'); return s?s.textContent:'';}
   var s0=sum(); if(!s0)bad.push('上面沒有成效統計');
   var want=(f0.oc==='iv')?'offer':'iv', b=c.querySelector('[data-oc="'+want+'"]');
   if(!b){document.querySelector('[data-tab="none"]').click(); return '卡上沒有記結果的按鈕';}
   b.click(); await T.idle();   // 後台記好(日期由「記結果」事件算)才畫
   var c2=T.card(fid);
   if(!c2)bad.push('記完卡片不見了');
   else{var dy=Math.round(c2.getBoundingClientRect().top-y0); if(Math.abs(dy)>2)bad.push('卡片移了 '+dy+'px');
     if(!c2.querySelector('[data-oc="'+want+'"].on'))bad.push('看不出記成什麼');}
   if(sum()===s0)bad.push('統計沒跟著變');
   if(((await T.state())[fid]||{}).oc!==want)bad.push('沒存進去');
   var u=document.querySelector('#snack .snack-undo'); if(!u)bad.push('沒有復原'); else u.click();
   await T.idle();
   var f1=(await T.state())[fid]||{};
   if((f1.oc||'')!==(f0.oc||'')||JSON.stringify(f1.oc_at||{})!==JSON.stringify(f0.oc_at||{}))bad.push('復原後跟原本不一樣');
   document.querySelector('[data-tab="none"]').click();
   return bad.join('；');
"""),
 ('面試準備:面完了的那幾場排在最後、一場下面一排結果鈕,按了就記、那一場離開面試清單',"""
   // 示範資料裡沒錄取那張記過一輪(六天前):改回面試中,它就是「面完了、還沒記結果」的那一場
   document.querySelector('[data-tab="sent"]').click(); await T.idle();
   var st=await T.state(), fid=Object.keys(st).filter(function(k){return st[k]&&st[k].oc==='rej';})[0], bad=[];
   if(!fid)return '已投出沒有記成沒錄取的卡';
   document.querySelectorAll('#app details.cogrp:not([open]) > summary.cohead').forEach(function(h){h.click();}); await T.idle();
   T.press('#app article[data-fid="'+fid+'"] [data-oc="iv"]'); await T.idle();
   document.querySelector('#tabs [data-tab="iv"]').click(); await T.idle();
   var v=document.querySelector('#app [data-ivview="iv"]:not(.on)'); if(v){v.click(); await T.idle();}   // 前面的檢查可能停在題庫、共有題(這台裝置記得)
   // 前面的面試檢查點進過某一場(看板記得),先回到面試清單
   var back=document.querySelector('#app [data-ivopen=""]'); if(back){back.click(); await T.idle();}
   var row=document.querySelector('#app .iv-oc[data-fid="'+fid+'"]'), hd=[...document.querySelectorAll('#app > h2.applyhd')].filter(function(h){return h.textContent.indexOf('面完了,記結果')===0;})[0];
   if(!hd)bad.push('沒有「面完了,記結果」那一段');
   else if(((hd.nextElementSibling||{}).textContent||'').indexOf('還在等結果')<0)bad.push('「面完了」那一段沒講這些還在等結果');
   if(!row)bad.push('面完了那一場底下沒有結果鈕');
   else{
     if(hd&&!(hd.compareDocumentPosition(row)&Node.DOCUMENT_POSITION_FOLLOWING))bad.push('結果鈕不在「面完了」那一段裡');
     var up=document.querySelector('#app > .ivlist .iv-jrow[data-ivopen="'+fid+'"]');
     if(up&&hd&&(up.compareDocumentPosition(hd)&Node.DOCUMENT_POSITION_FOLLOWING))bad.push('面完了那一場還排在還沒面的前面');
     if(row.querySelector('.oc-b.on'))bad.push('面完了那一場的結果列亮著某個結果(看起來像已經記好了)');
     if(row.querySelector('[data-oc="iv"]')||!row.querySelector('[data-ivround="'+fid+'"]'))bad.push('面完了那一場還有按了不會變的「面試中」,或沒有「有下一關」(記下一輪時間)');
     else{T.press('#app .iv-oc[data-fid="'+fid+'"] [data-ivround]'); await T.idle();
       if(!document.getElementById('ivr-date'))bad.push('按「有下一關」沒有打開記時間的視窗');
       var x=document.querySelector('#rzmodal .rzm-x'); if(x){x.click(); await T.idle();}}
     T.press('#app .iv-oc[data-fid="'+fid+'"] [data-oc="rej"]'); await T.idle();
     if(((await T.state())[fid]||{}).oc!=='rej')bad.push('按「沒錄取」沒存進去');
     if(document.querySelector('#app > .ivlist .iv-jrow[data-ivopen="'+fid+'"]'))bad.push('記成沒錄取之後還在面試清單上');}
   document.querySelector('[data-tab="none"]').click();
   return bad.join('；');
 """),
 ('面試準備:面完了的那一場記了 Offer 還在清單上、Offer 亮著,能改回面試中或改成別的結果',"""
   // 面試準備的名單除了面試中也收 Offer 的卡:記了 Offer 不離開清單,所以結果鈕要亮、要能再改
   document.querySelector('[data-tab="sent"]').click(); await T.idle();
   var st=await T.state(), fid=Object.keys(st).filter(function(k){return st[k]&&st[k].oc==='rej';})[0], bad=[];
   if(!fid)return '已投出沒有記成沒錄取的卡';
   document.querySelectorAll('#app details.cogrp:not([open]) > summary.cohead').forEach(function(h){h.click();}); await T.idle();
   T.press('#app article[data-fid="'+fid+'"] [data-oc="iv"]'); await T.idle();
   document.querySelector('#tabs [data-tab="iv"]').click(); await T.idle();
   var v=document.querySelector('#app [data-ivview="iv"]:not(.on)'); if(v){v.click(); await T.idle();}   // 前面的檢查可能停在題庫、共有題(這台裝置記得)
   var back=document.querySelector('#app [data-ivopen=""]'); if(back){back.click(); await T.idle();}
   var sel='#app .iv-oc[data-fid="'+fid+'"]';
   T.press(sel+' [data-oc="offer"]'); await T.idle();
   if(((await T.state())[fid]||{}).oc!=='offer')bad.push('按 Offer 沒存進去');
   var row=document.querySelector(sel);
   if(!row)bad.push('記了 Offer 那一場從「面完了」不見了');
   else{
     if(!row.querySelector('[data-oc="offer"].on'))bad.push('記了 Offer,Offer 鈕沒亮(看起來像沒記到)');
     if(!row.querySelector('[data-oc="iv"]'))bad.push('記了 Offer 的那一場沒有改回「面試中」的鈕');
     else{T.press(sel+' [data-oc="iv"]'); await T.idle();
       if(((await T.state())[fid]||{}).oc!=='iv')bad.push('從 Offer 改回面試中沒存進去');
       row=document.querySelector(sel);
       if(!row)bad.push('改回面試中那一場從清單不見了');
       else if(row.querySelector('.oc-b.on'))bad.push('改回面試中,結果列還亮著某個結果');}
     T.press(sel+' [data-oc="offer"]'); await T.idle();
     T.press(sel+' [data-oc="rej"]'); await T.idle();
     if(((await T.state())[fid]||{}).oc!=='rej')bad.push('從 Offer 改成沒錄取沒存進去');}
   document.querySelector('[data-tab="none"]').click();
   return bad.join('；');
 """),
 ('面試準備:還沒記面試時間的那一場,清單那一列旁邊就有「記時間」,按了打開記時間的視窗',"""
   // 示範資料裡等回音那張(沒記過面試時間):改成面試中,它就是清單上還沒記時間的那一場;測完改回等回音
   document.querySelector('[data-tab="sent"]').click(); await T.idle();
   var st=await T.state(), fid=Object.keys(st).filter(function(k){return st[k]&&st[k].app==='sent'&&!st[k].oc;})[0], bad=[];
   if(!fid)return '已投出沒有等回音的卡';
   document.querySelectorAll('#app details.cogrp:not([open]) > summary.cohead').forEach(function(h){h.click();}); await T.idle();
   T.press('#app article[data-fid="'+fid+'"] [data-oc="iv"]'); await T.idle();
   document.querySelector('#tabs [data-tab="iv"]').click(); await T.idle();
   var v=document.querySelector('#app [data-ivview="iv"]:not(.on)'); if(v){v.click(); await T.idle();}   // 別條留在題庫、共有題(這台裝置記得)
   var back=document.querySelector('#app [data-ivopen=""]'); if(back){back.click(); await T.idle();}
   var sel='#app .iv-jw [data-ivround="'+fid+'"][data-ivat=""]';
   if(!document.querySelector(sel))bad.push('還沒記時間的那一場,清單那一列旁邊沒有「記時間」');
   else{T.press(sel); await T.idle();
     if(!document.getElementById('ivr-date'))bad.push('按「記時間」沒有打開記時間的視窗');
     var x=document.querySelector('#rzmodal .rzm-x'); if(x){x.click(); await T.idle();}}
   document.querySelector('[data-tab="sent"]').click(); await T.idle();
   document.querySelectorAll('#app details.cogrp:not([open]) > summary.cohead').forEach(function(h){h.click();}); await T.idle();
   T.press('#app article[data-fid="'+fid+'"] [data-oc=""]'); await T.idle();
   if(((await T.state())[fid]||{}).oc)bad.push('改回等回音沒存進去');
   document.querySelector('[data-tab="none"]').click();
   return bad.join('；');
 """),
 ('已投遞成效:來源平台拆分與拒絕理由連回原文',"""
   var t=document.querySelector('[data-tab="sent"]'); if(!t)return '沒有已投遞分頁'; t.click(); await T.idle();
   var funnel=document.querySelector('#funnel'), sum=funnel&&funnel.querySelector('.fn-sum');
   if(!funnel||!sum){document.querySelector('[data-tab="none"]').click(); return '沒有成效統計';}
   if(!funnel.open)sum.click(); await T.idle();
   var rows=[...funnel.querySelectorAll('.fn-t tbody tr')], start=rows.findIndex(function(r){
     return r.classList.contains('fn-g')&&r.textContent.trim()==='來源平台';
   }), platformRows=[];
   if(start<0){document.querySelector('[data-tab="none"]').click(); return '沒有來源平台拆分';}
   for(var i=start+1;i<rows.length&&!rows[i].classList.contains('fn-g');i++)platformRows.push(rows[i]);
   var platforms={}; platformRows.forEach(function(r){platforms[r.cells[0].textContent.trim()]=r.cells[1].textContent.trim();});
   if(platforms['board-x.example']!=='1'||platforms['board-y.example']!=='1'){
     document.querySelector('[data-tab="none"]').click(); return '平台列或各列投出數不符: '+JSON.stringify(platforms);
   }
   var reason=funnel.querySelector('.fn-reasons li'), link=reason&&reason.querySelector('a.fn-source');
   if(!reason||!reason.textContent.includes('示範拒絕理由')){
     document.querySelector('[data-tab="none"]').click(); return '沒有顯示拒絕理由';
   }
   if(!link||link.getAttribute('href')!=='https://mail.example/thread/demo-rejection'||
      link.textContent.trim()!=='查看原文'||link.target!=='_blank'||!link.rel.includes('noopener')){
     document.querySelector('[data-tab="none"]').click(); return '拒絕理由沒有可回原文的連結';
   }
   funnel.open=false; document.querySelector('[data-tab="none"]').click();
   return '';
 """),
 ('已投遞分區:同一家公司的卡分在不同區(等回音、已結束),每區展開看到的都是自己那區的卡,不重複、不跑錯公司',"""
   document.querySelector('[data-tab="sent"]').click(); await T.idle();
   var st=await T.state(), bad=[], seen={};
   var SEC={'Offer':'offer','面試中':'iv','等回音':'wait','已結束':'end'}, END={rej:1,ghost:1,wd:1};
   function secOf(f){var s=(f||{}).oc||''; return END[s]?'end':(s||'wait');}
   var grps=[].slice.call(document.querySelectorAll('#app .applygrp'));
   for(var g=0;g<grps.length;g++){
     var h=grps[g].querySelector('h2'), k=null;
     Object.keys(SEC).forEach(function(l){if(h&&h.textContent.trim().indexOf(l)===0)k=SEC[l];});
     if(!k)continue;
     var cos=[].slice.call(grps[g].querySelectorAll('.cogrp'));
     for(var i=0;i<cos.length;i++){if(!cos[i].open){cos[i].querySelector('summary').click(); await T.idle();}
       var co=cos[i].querySelector('.coname').textContent;
       [].slice.call(cos[i].querySelectorAll('article[data-fid]')).forEach(function(a){var id=a.getAttribute('data-fid');
         if(seen[id])bad.push('同一張卡畫了兩次:'+id.slice(-30));
         seen[id]=1;
         if(secOf(st[id])!==k)bad.push('「'+h.textContent.replace(/\\s+\\d+$/,'')+'」的「'+co+'」底下畫出別區的卡:'+id.slice(-30));});}}
   document.querySelector('[data-tab="none"]').click();
   return bad.slice(0,4).join('；');
 """),
 ('已投出:成效摘要下面一列狀態篩選,選一種只留那一組、張數跟選單寫的一樣,按「全部」回來,卡的狀態不動',"""
   document.querySelector('[data-tab="sent"]').click(); await T.idle();
   var bad=[], s0=JSON.stringify(await T.state()), sel='#app [data-ctl="sent"]', b=document.querySelector(sel);
   if(!b){document.querySelector('[data-tab="none"]').click(); return '已投出在成效摘要和分組清單之間沒有狀態篩選';}
   function groups(){return [].slice.call(document.querySelectorAll('#app .applygrp h2.applyhd')).map(function(h){
     return [h.firstChild.textContent.trim(),+((h.querySelector('.n')||{}).textContent||-1),h.closest('.applygrp'),h];}).filter(function(g){
     return ['Offer','面試中','等回音','已結束'].indexOf(g[0])>=0;});}
   var fn=document.querySelector('#funnel'), g1=(groups()[0]||[])[3];
   if((fn&&!(fn.compareDocumentPosition(b)&Node.DOCUMENT_POSITION_FOLLOWING))||(g1&&!(b.compareDocumentPosition(g1)&Node.DOCUMENT_POSITION_FOLLOWING)))
     bad.push('狀態篩選不在成效摘要和分組清單之間');
   b.click(); await T.idle();
   var opts=[].slice.call(document.querySelectorAll('#ctlmenu .ctlopt')).map(function(o){
     return [o.getAttribute('data-val'),o.querySelector('span').textContent.trim(),+((o.querySelector('b')||{}).textContent||-1)];});
   b.click(); await T.idle();
   var names=opts.map(function(o){return o[1];}).join('/');
   if(names!=='全部/等回音/面試中/Offer/已結束')bad.push('選項是「'+names+'」,不是「全部/等回音/面試中/Offer/已結束」');
   async function pick(v){document.querySelector(sel).click(); await T.idle();
     var o=document.querySelector('#ctlmenu .ctlopt[data-val="'+v+'"]'); if(o){o.click(); await T.idle();} return !!o;}
   for(var i=1;i<opts.length;i++){var o=opts[i];
     if(!await pick(o[0])){bad.push('選單沒有「'+o[1]+'」');continue;}
     var gs=groups(), v=(document.querySelector(sel+' .ctl-v')||{}).textContent;
     if(v!==o[1])bad.push('選了「'+o[1]+'」,篩選鈕上寫「'+v+'」');
     if(gs.length!==1||gs[0][0]!==o[1]){bad.push('選了「'+o[1]+'」,畫面上的組是「'+gs.map(function(g){return g[0];}).join('、')+'」');continue;}
     if(gs[0][1]!==o[2])bad.push('選了「'+o[1]+'」,選單寫 '+o[2]+' 張,組標題寫 '+gs[0][1]+' 張');
     var cos=[].slice.call(gs[0][2].querySelectorAll('.cogrp'));
     for(var c=0;c<cos.length;c++){if(!cos[c].open){cos[c].querySelector('summary').click(); await T.idle();}}
     var n=gs[0][2].querySelectorAll('article[data-fid]').length;
     if(n!==o[2])bad.push('選了「'+o[1]+'」,選單寫 '+o[2]+' 張,打開是 '+n+' 張');}
   if(!await pick('all'))bad.push('選單沒有「全部」');
   else{var all=groups(), sum=all.reduce(function(a,g){return a+g[1];},0), want=opts.slice(1).filter(function(o){return o[2]>0;}).length;
     if(all.length!==want||sum!==opts[0][2])bad.push('按「全部」回來,畫面是 '+all.length+' 組 '+sum+' 張,選單寫全部 '+opts[0][2]+' 張、有卡的 '+want+' 組');}
   if(JSON.stringify(await T.state())!==s0)bad.push('篩完卡的狀態變了');
   document.querySelector('[data-tab="none"]').click();
   return bad.join('；');
 """),
]
CHECKS=CHECKS+OUTCOME_CHECKS
# 使用者只碰網頁就要能把 jobsalvo 設定好、修正分錯的卡(不用叫任何人改檔)。
WEB_CHECKS: list[tuple] = [
 ('設定頁:一進來看得到「開始前」清單,每一塊預設收起,點清單那一項就打開那一塊,存檔鈕在',"""
   document.querySelector('[data-tab="cfg"]').click(); await T.idle();
   var bad=[];
   if(!document.querySelector('#app .cfg-check'))bad.push('沒有開始前清單');
   if(document.querySelector('#app details.cfg-d[open]'))bad.push('一進來就有一塊是開著的');
   if(!document.querySelector('#app [data-cfsave]'))bad.push('沒有儲存鈕');
   // 清單只有兩項(履歷、agent 與瀏覽器):以前寫的是已經拿掉的「偏好筆記」,找不到就略過,這條一直沒驗到
   for(const g of ['cfg:resumes','cfg:agent']){
     T.press('#app [data-cfgo="'+g+'"]'); await T.idle();
     var d=document.querySelector('#app details[data-fold="'+g+'"]');
     if(!d||!d.open)bad.push('點開始前清單的「'+g+'」沒有打開那一塊'); else d.querySelector('summary').click();}
   document.querySelector('[data-tab="none"]').click(); await T.idle();
   return bad.join('；');
 """),
 ('設定頁:找缺與判斷的每一種做法(含整理偏好筆記)可各自選取並存回',"""
   document.querySelector('[data-tab="cfg"]').click(); await T.idle();
   var bad=[], original=null, realTimeout=window.setTimeout;
   try{
     var fold=document.querySelector('details[data-fold="cfg:research-skills"]');
     if(!fold)return '找不到找缺與判斷的做法那一區';
     if(!fold.open)fold.querySelector('summary').click();
     var selects=[...document.querySelectorAll('select[data-cf^="research.skills."]')];
     var settings0=await fetch('/api/settings').then(function(r){return r.json();});
     var want=Object.keys(((settings0.effective||{}).research||{}).skills||{}).length;   // 產品有幾種做法就有幾個選單
     if(!want||selects.length!==want)return '找缺與判斷的做法選單數量不對:'+selects.length+'(應該 '+want+')';
     if(selects.some(function(s){return s.options[0].value!=='';}))return '空白選項沒有沿用產品預設';
     var settings=await fetch('/api/settings').then(function(r){return r.json();});
     original=JSON.parse(JSON.stringify(settings.settings||{}));
     var tasks=settings.research_skill_tasks||[];
     if(tasks.length!==want||tasks.some(function(x){return !x.default_content||!x.default_content.trim();}))
       return '設定頁沒有拿到每一份預設 skill 的完整內容('+tasks.length+'/'+want+')';
     for(var i=0;i<tasks.length;i++){
       var preview=document.querySelector('[data-research-default="'+tasks[i].key+'"]');
       if(!preview||preview.textContent!==tasks[i].default_content)
         return '設定頁看不到「'+tasks[i].label+'」的預設全文';
     }
     var common=tasks.find(function(x){return x.key==='common';});
     var commonCard=document.querySelector('[data-research-skill="common"]');
     var copy=commonCard&&commonCard.querySelector('[data-cfresearch-copy="common"]');
     if(!copy)return '共通 skill 沒有「拿預設改成自己的」';
     copy.click();
     var editor=commonCard.querySelector('[data-cfresearch-editor="common"]');
     var content=commonCard.querySelector('[data-cfresearch-content="common"]');
     if(!editor||editor.hidden||!content||content.value!==common.default_content)
       return '編輯欄沒有以共通預設全文起稿';
     content.value+=' BOARD-CHECK-EDITED-DEFAULT';
     content.dispatchEvent(new Event('input',{bubbles:true}));
     var create=commonCard.querySelector('[data-cfresearch-save="common"]');
     if(!create)return '沒有儲存並選用的按鈕';
     create.click();
     var selected=null, said='';
     await T.until(async function(){said=T.snack()||said;
       saved=await fetch('/api/settings').then(function(r){return r.json();});
       selected=(((saved.settings||{}).research||{}).skills||{}).common;
       return selected&&selected!=='';},15000);
     // 伺服器先存好,頁面接著才重讀設定、重畫選單;等畫面跟上(之前立刻看,慢一點就誤報)
     await T.until(function(){var x=document.querySelector('select[data-cf="research.skills.common"]'); return x&&x.value===selected;},15000);
     var commonSelect=document.querySelector('select[data-cf="research.skills.common"]');
     if(!selected||!selected.startsWith('custom/skills/')||!commonSelect||commonSelect.value!==selected)
       return '儲存後沒有立即選用新建的共通 skill'+(said?'(畫面說:'+said+')':'');
     var path='custom/skills/board-check.md';
     selects=[...document.querySelectorAll('select[data-cf^="research.skills."]')];
     for(var i=0;i<selects.length;i++){
       if(![...selects[i].options].some(function(o){return o.value===path;}))
         return '選單沒有列出使用者 skill; options='+JSON.stringify([...selects[i].options].map(function(o){return o.value;}))+
           '; API='+JSON.stringify((settings.skills||[]).map(function(s){return s.path;}));
       if(selects[i].value!==path){selects[i].value=path; selects[i].dispatchEvent(new Event('change',{bubbles:true}));}
     }
     window.setTimeout=function(fn,ms){return ms===700?0:realTimeout.apply(window,arguments);};
     var save=document.querySelector('#app [data-cfsave]');
     if(!save)return '找不到儲存設定按鈕';
     save.click();
     var saved=null;
     await T.until(async function(){
       saved=await fetch('/api/settings').then(function(r){return r.json();});
       var values=((saved.settings||{}).research||{}).skills||{};
       return ['common','deep','wide','dir','judge'].every(function(k){return values[k]===path;});},15000);
     var values=((saved.settings||{}).research||{}).skills||{};
     if(!['common','deep','wide','dir','judge'].every(function(k){return values[k]===path;}))
       bad.push('每一份 skill 沒有各自記住');
   }catch(e){bad.push('操作找缺與判斷的做法出錯:'+e.message);}
   finally{
     await T.idle();   // 同上:存檔請求都回來、重載被擋掉之後才還原 setTimeout
     window.setTimeout=realTimeout;
     if(original!==null)try{
       var restored=await fetch('/api/settings',{method:'POST',headers:{'Content-Type':'application/json'},
         body:JSON.stringify({settings:original})});
       var result=await restored.json();
       if(!restored.ok||!result.ok)bad.push('無法還原沙箱設定:'+(result.msg||restored.status));
     }catch(e){bad.push('還原沙箱設定出錯:'+e.message);}
     document.querySelector('[data-tab="none"]').click(); await T.idle();
   }
   return bad.join('；');
 """),
 ('卡片 ⋯:移除文字看得到、分類選項先隱藏;改類別存得住、選「照關鍵字」就拿掉',"""
   document.querySelector('[data-tab="all"]').click(); await T.idle();
   var c=T.open(); if(!c)return '找不到卡片';
   var fid=c.getAttribute('data-fid'), bad=[];
   var ob=c.querySelector('[data-omore]'); if(ob){ob.scrollIntoView({block:'center'}); await T.frame(); ob.click(); await T.idle();}
   var rm=c.querySelector('[data-rm="1"]'); if(!rm)return '⋯ 裡沒有「移除」';
   var range=document.createRange(); range.selectNodeContents(rm);
   var rect=range.getBoundingClientRect();
   if(rect.left<0||rect.right>innerWidth)return '移除文字超出畫面';
   var cats=c.querySelector('.catpick-m');
   if(!cats||cats.offsetParent)return '未按「改類別」就顯示分類選項';
   var op=c.querySelector('[data-catopen]'); if(!op)return '⋯ 裡沒有「🗂 改類別」';
   op.click(); await T.idle();
   if(!cats.offsetParent)return '按「改類別」後看不到分類選項(整個選單收起來了)';
   var mr=cats.closest('.more-m').getBoundingClientRect(); if(mr.top<0||mr.bottom>innerHeight||mr.left<0||mr.width>300)bad.push('類別清單打開後選單超出畫面或撐太寬(上 '+Math.round(mr.top)+'、下 '+Math.round(mr.bottom)+'、寬 '+Math.round(mr.width)+',畫面高 '+innerHeight+')');
   var picks=[...c.querySelectorAll('[data-catpick]')].filter(function(b){return b.getAttribute('data-catpick');});
   if(picks.length<2)return '改類別的選單沒有列出類別';
   var want=picks[picks.length-1].getAttribute('data-catpick'); picks[picks.length-1].click(); await T.idle();
   if(((await T.state())[fid]||{}).cat!==want)bad.push('改的類別沒存進去');
   if(cats.offsetParent)bad.push('選了類別,選單沒收起來');
   c=T.card(fid)||document.querySelector('#app article[data-fid="'+CSS.escape(fid)+'"]');
   if(c){var ob2=c.querySelector('[data-omore]'); if(ob2){ob2.click(); await T.idle();}
     var op2=c.querySelector('[data-catopen]'); if(op2){op2.click(); await T.idle();
       var clr=c.querySelector('[data-catpick=""]'); if(clr){clr.click(); await T.idle();}}}
   if(((await T.state())[fid]||{}).cat)bad.push('選「照關鍵字」之後指定的類別還在');
   document.querySelector('[data-tab="none"]').click(); await T.idle();
   return bad.join('；');
 """),
]
WEB_CHECKS.append(('設定頁:偏好筆記分開顯示、編輯後存得住,手改假設會成為使用者自訂',"""
   document.querySelector('[data-tab="cfg"]').click(); await T.idle();
   var bad=[];
   var go=document.querySelector('#app [data-cfgo="cfg:preferences"]');
   if(go)go.click(); else {var f=document.querySelector('#app details[data-fold="cfg:preferences"]'); if(f&&!f.open)f.querySelector('summary').click();}
   await T.idle();
   var custom=document.querySelector('#app textarea[data-cft="preferences_custom"]');
   var agent=document.querySelector('#app textarea[data-cft="preferences_agent"]');
   if(!custom||!agent)return '偏好筆記沒有分開的使用者自訂和 Agent 假設欄位';
   if(custom.value.indexOf('使用者自訂原話')<0||agent.value.indexOf('Agent 假設原文')<0){
     return '使用者自訂與 Agent 假設沒有顯示在各自欄位';
   }
   var save=document.querySelector('#app [data-cfsave]'); if(!save)return '找不到儲存設定按鈕';
   // 儲存鈕會延遲重載頁面;這裡驗證內容存進去,讓同一個 browser session 後續檢查可續跑。
   var oldTimeout=window.setTimeout;
   window.setTimeout=function(fn,delay){
     if(delay===700&&String(fn).indexOf('location.reload')>=0)return 0;
     return oldTimeout(fn,delay);
   };
   try{
     custom.value='使用者自訂已修改'; custom.dispatchEvent(new Event('input',{bubbles:true}));
      agent.value=agent.value+'\\n- 使用者改過的假設'; agent.dispatchEvent(new Event('input',{bubbles:true}));
     save.click();
     var d=null;
     await T.until(async function(){d=await fetch('/api/settings').then(function(r){return r.json();});
       return d.texts&&d.texts.preferences_custom.indexOf('使用者改過的假設')>=0;},8000);
     if(!d.texts||d.texts.preferences_custom.indexOf('使用者自訂已修改')<0)
       bad.push('使用者自訂沒有存好');
     if(!d.texts||d.texts.preferences_agent.indexOf('Agent 假設原文')<0)
       bad.push('原有 Agent 假設沒有保留');
     if(!d.texts||d.texts.preferences_custom.indexOf('使用者改過的假設')<0)
       bad.push('使用者編輯的假設沒有標成使用者自訂');
     if(d.texts&&d.texts.preferences_agent.indexOf('使用者改過的假設')>=0)
       bad.push('使用者編輯的假設仍被標成 Agent 假設');
   }finally{
     // 存檔回來才會排「0.7 秒後重載」;要等請求都回來了才還原 setTimeout,
     // 不然回應慢一點(機器忙),重載就用真的 setTimeout 排上去,下一條檢查跑到一半頁面被換掉。
     await T.idle(); window.setTimeout=oldTimeout;}
   document.querySelector('[data-tab="none"]').click(); await T.idle();
   return bad.join('；');
 """))

WEB_CHECKS.append(('設定頁:網站筆記可新增、編輯、刪除,來源輪次打開證據夾、文字框至少卡片內寬九成',"""
   document.querySelector('[data-tab="cfg"]').click(); await T.idle();
   var bad=[], fold=document.querySelector('#app details[data-fold="cfg:website-notes"]');
   if(!fold)return '找不到網站筆記設定';
   if(!fold.open)fold.querySelector('summary').click();
   await T.idle();
   var textareas=[...fold.querySelectorAll('textarea[data-wn-text],textarea[data-wn-new-text]')];
   var narrow=textareas.filter(function(textarea){
     var card=textarea.closest('.cfg-card');
     return !card||textarea.getBoundingClientRect().width<card.clientWidth*.9;
   });
   if(narrow.length)bad.push(narrow.length+' 個網站筆記文字框不到卡片內寬九成');
   var source=document.querySelector('[data-wn-source="'+P.source_id+'"]');
   if(!source)return '有證據輪次的筆記沒有來源連結';
   var evidence=await fetch(source.getAttribute('href'));
   if(!evidence.ok||!(await evidence.text()).includes('events.jsonl'))bad.push('來源連結沒有打開該輪證據夾');
   var url='https://website-notes-ui-check.example/jobs/570';
   var addUrl=document.querySelector('[data-wn-url]'), addText=document.querySelector('[data-wn-new-text]');
   var add=document.querySelector('[data-wn-add]');
   if(!addUrl||!addText||!add)return '沒有新增網站筆記的欄位';
   addUrl.value=url; addText.value='BOARD-CHECK-WEBSITE-NOTE-570'; add.click();
   var created=null;
   await T.until(async function(){
     var d=await fetch('/api/settings/website_notes').then(function(r){return r.json();});
     created=(d.notes||[]).find(function(n){return n.url===url&&n.text==='BOARD-CHECK-WEBSITE-NOTE-570';});
     return !!created;
   },10000);
   if(!created)return '新增的網站筆記沒有存起來';
   await T.until(function(){return !!document.querySelector('[data-wn-text="'+created.id+'"]');},5000);
   var editor=document.querySelector('[data-wn-text="'+created.id+'"]');
   var save=document.querySelector('[data-wn-save="'+created.id+'"]');
   if(!editor||!save)return '新增筆記沒有出現在設定頁';
   editor.value='BOARD-CHECK-WEBSITE-NOTE-570-EDITED'; save.click();
   await T.until(async function(){
     var d=await fetch('/api/settings/website_notes').then(function(r){return r.json();});
     var n=(d.notes||[]).find(function(x){return x.id===created.id;});
     return n&&n.text==='BOARD-CHECK-WEBSITE-NOTE-570-EDITED'&&n.author==='user';
   },10000);
   var updated=(await fetch('/api/settings/website_notes').then(function(r){return r.json();})).notes||[];
   if(!updated.some(function(n){return n.id===created.id&&n.text==='BOARD-CHECK-WEBSITE-NOTE-570-EDITED'&&n.author==='user';}))
     bad.push('編輯後沒有保存為使用者自訂');
   var remove=document.querySelector('[data-wn-delete="'+created.id+'"]');
   if(!remove)return '沒有刪除網站筆記的按鈕';
   remove.click();
   await T.until(async function(){var d=await fetch('/api/settings/website_notes').then(function(r){return r.json();});
     return !(d.notes||[]).some(function(n){return n.id===created.id;});},10000);
   await T.until(function(){return !document.querySelector('[data-wn-text="'+created.id+'"]');},5000);
   if((await fetch('/api/settings/website_notes').then(function(r){return r.json();})).notes.some(function(n){return n.id===created.id;}))
     bad.push('刪除後筆記仍存在');
   var undo=document.querySelector('#snack .snack-undo');
   if(!undo)bad.push('刪除網站筆記後沒有復原按鈕');
   else{
     undo.click();
     await T.until(async function(){var d=await fetch('/api/settings/website_notes').then(function(r){return r.json();});
       return (d.notes||[]).some(function(n){return n.id===created.id&&n.text==='BOARD-CHECK-WEBSITE-NOTE-570-EDITED';});},10000);
     await T.until(function(){return !!document.querySelector('[data-wn-delete="'+created.id+'"]');},5000);
     var restored=document.querySelector('[data-wn-delete="'+created.id+'"]');
     if(!restored)bad.push('復原後網站筆記沒有回到設定頁');
     else restored.click();
     await T.until(async function(){var d=await fetch('/api/settings/website_notes').then(function(r){return r.json();});
       return !(d.notes||[]).some(function(n){return n.id===created.id;});},10000);
   }
   document.querySelector('[data-tab="none"]').click(); await T.idle();
   return bad.join('；');
 """,'website_note_board_check'))

WEB_CHECKS.append(('設定頁:同步清單顯示事實標記、本機前後值、所有比較頁、分組與變動數',"""
   document.querySelector('[data-tab="cfg"]').click(); await T.idle();
   var fold=document.querySelector('details[data-fold="cfg:resumes"]');
   if(!fold)return '找不到履歷設定';
   if(!fold.open)fold.querySelector('summary').click(); await T.idle();
   var list=fold.querySelector('.cfg-sync-list');
   if(!list)return '找不到同步改動清單';
   var bad=[], text=list.textContent, pages=[...list.querySelectorAll('details.cfg-sync-page')];
    if(!text.includes('原稿一字不差找到'))bad.push('沒有列事實標記');
    if(!text.includes('改前讀得到：是；改後讀得到：否'))bad.push('沒有列刪除項目的前後讀取狀態');
   if(!text.includes('履歷摘要')||!text.includes('原本的摘要')||!text.includes('新版摘要'))
     bad.push('沒有列這次本機原稿的改前與改後');
   if(!text.includes('程式比對 2 頁；共 1 處可見變動'))bad.push('比較頁數或變動總數不符');
   if(pages.length!==2)bad.push('比較了 '+pages.length+' 頁,應為 2 頁');
   if(pages.length===2&&(!pages[0].textContent.includes('sync.example/profile/one')||
      !pages[1].textContent.includes('sync.example/profile/two')||
      !pages[1].textContent.includes('這一頁沒有可見文字變動')))
     bad.push('頁面沒有按分頁分組或沒有列出未變動頁');
   var unchanged=[...fold.querySelectorAll('.cfg-sync-list')].find(function(row){
     return row.textContent.includes('sync.example/profile/three');
   });
   if(!unchanged||!unchanged.textContent.includes('程式比對 1 頁；共 0 處可見變動')||
      !unchanged.textContent.includes('sync.example/profile/three · 0 處')||
      !unchanged.textContent.includes('這一頁沒有可見文字變動'))bad.push('沒有變動的頁面被算成可見變動');
   if(list.querySelectorAll('.cfg-sync-change details').length!==1)bad.push('改動不能逐筆展開');
   if(list.querySelectorAll('.cfg-sync-shot img').length!==2)bad.push('改動缺少改前或改後截圖');
   document.querySelector('[data-tab="none"]').click(); await T.idle();
   return bad.join('；');
 """,'sync_review'))

WEB_CHECKS.append(('設定頁與你的履歷:中文原始履歷改過、英文沒改就標還沒跟上,按「英文不用改」就消失',r"""
   var bad=[], original=(await (await fetch('/api/settings')).json()).settings;
   async function save(settings){var v=(await (await fetch('/api/settings')).json()).version;
     var r=await fetch('/api/settings',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({settings:settings,version:v})});
     if(!r.ok)bad.push('副本設定存不進去');}
   function put(path,text){return fetch('/api/file?path='+encodeURIComponent(path),{method:'PUT',body:text});}
   async function openResumes(){document.querySelector('[data-tab="none"]').click(); await T.idle();
     document.querySelector('[data-tab="cfg"]').click(); await T.idle();
     var fold=await T.until(function(){return document.querySelector('details[data-fold="cfg:resumes"]');});
     if(!fold.open)fold.querySelector('summary').click(); await T.idle(); return fold;}
   try{
     var changed=JSON.parse(JSON.stringify(original)), row=changed.resume.resumes[0];
     row.files={zh:'resume/langs-zh.md',en:'resume/langs-en.md'};
     await put('resume/langs-zh.md','中文第一版'); await put('resume/langs-en.md','English v1'); await save(changed);
     await openResumes();
     if(document.querySelector('[data-langok]'))bad.push('還沒改過就標沒跟上');
     await put('resume/langs-zh.md','中文第二版');
     var fold=await openResumes(), late=await T.until(function(){return document.querySelector('details[data-fold="cfg:resumes"] [data-langok]');});
     if(!late)return bad.concat('改了中文,設定頁沒說英文還沒跟上').join('；');
     if(!late.parentNode.textContent.includes('中文原始履歷改過，英文原始履歷還沒跟上'))bad.push('標的話不對:'+late.parentNode.textContent);
     late.click();
     if(!await T.until(function(){return !document.querySelector('details[data-fold="cfg:resumes"] [data-langok]');}))bad.push('按了「英文不用改」還在');
     await openResumes();
     if(document.querySelector('[data-langok]'))bad.push('重新打開又標沒跟上');
   }finally{await save(original); document.querySelector('[data-tab="none"]').click(); await T.idle();}
   return bad.join('；');
 """))

WEB_CHECKS.append(('首頁「要你處理」:散在各頁要你動手的事列在最上面,點 Agent 回報那一顆就打開回報、捲到那裡;其他分頁收成一行',"""
   // 放一件要你處理的回報(跟步數量測同一種假回報),檢查完拿掉
   var st0=await T.state(), box0=(st0.__inbox__||[]).slice();
   await T.put('__inbox__',box0.concat([{id:'boardcheck-wait',at:'2026-10-30T00:00:00',from:'代投',msg:'檢查用：待你確認資料',need:'確認申請資料',n:1,url:'https://example.com/login'}]));
   await T.resync();
   document.querySelector('[data-tab="none"]').click(); await T.idle();
   var bad=[], row=document.querySelector('#waitbar .waitrow');
   if(!row){await T.put('__inbox__',box0); await T.resync(); return '首頁有要你處理的回報,最上面卻沒有「要你處理」';}
   var d=document.querySelector('#inboxbar details.inbox-d'); if(d)d.open=false;
   var ob=row.querySelector('[data-openinbox]');
   if(!ob||!/^\\s*\\d+\\s*則回報要你做/.test(ob.textContent))bad.push('「要你處理」的回報那一格沒寫幾則回報要你做');
   if(ob&&!/最急：確認申請資料/.test((ob.querySelector('.wt-sub')||{}).textContent||''))bad.push('「要你處理」的回報那一格沒有另起一行寫最急那則要做什麼');
   if(d&&/要你處理/.test(d.querySelector('summary').textContent))bad.push('下面回報那一列又叫「要你處理」,跟上面那一列同名');
   T.press('#waitbar [data-openinbox]'); await T.idle();
   d=document.querySelector('#inboxbar details.inbox-d');
   if(!d||!d.open)bad.push('按了回報那一顆,回報沒有打開');
   else{var r=d.getBoundingClientRect(); if(r.top<0||r.top>window.innerHeight)bad.push('按了回報那一顆,回報不在畫面上'); d.open=false; await T.frame(); await T.idle();}
   // 其他每一頁:收成一行,寫得出有回報要做;填表進度、回報收在它後面,打開才看得到、點得到
   for(var k of ['like','ready','ship','sent','iv','rm','cfg']){
     document.querySelector('#tabs [data-tab="'+k+'"]').click(); await T.idle();
     var w=document.querySelector('#topbars .wait-d'), ib=document.getElementById('inboxbar');
     if(!w||!w.offsetParent||w.open||!/回報 \\d+/.test(w.querySelector('summary').textContent)){bad.push(k+' 沒有收成一行的「要你處理」'); continue;}
     if(document.querySelector('#waitbar .waitrow'))bad.push(k+' 把首頁那一大塊也攤開了');
     if(ib.offsetParent)bad.push(k+' 收著時回報還另外佔一列');
     w.querySelector('summary').click(); await T.idle();
     if(!ib.offsetParent)bad.push(k+' 打開之後看不到回報');
     if(k==='rm'){T.press('#waitbar [data-openinbox]'); await T.idle(); var od=document.querySelector('#inboxbar details.inbox-d'); if(!od||!od.open)bad.push('已移除頁按回報那一格,沒有打開那一則'); else od.open=false;}
     w=document.querySelector('#topbars .wait-d'); if(w.open)w.querySelector('summary').click(); await T.idle();}
   document.querySelector('[data-tab="none"]').click(); await T.idle();
   await T.put('__inbox__',box0); await T.resync();
   return bad.join('；');
 """))

CHECKS=CHECKS+WEB_CHECKS
# ── 表單答案庫、代投、agent 回報那幾條(規矩寫法一樣:會失敗的檢查)──
#
# 守的規矩:
#   · 答案只有一個真相:表單答案庫。表單上只記用了哪一條,卡片上的表單只剩一行,
#     要看要改答案一律去答案庫。
#   · 任何推論的東西先進答案庫、標「我推論的」,他確認一次,用到它的每張卡一起算過,分頁 ⚠ 只算一次。
#   · 答案庫每一條都能在看板上改、新增、刪,每一顆按鈕按了都能復原(怕手滑)。改值就是確認;值一改,
#     還沒送出的表單標「雇主網頁待重打」,已投遞的不標。還沒送出的表單在用的,刪除變成「清掉答案」(題目留著、下一輪 agent 代填)。
#   · 每條答案分「共用」和「這缺專用」:我先判斷,他按一下切換(可復原)。這缺專用的連到那個 JD。
#   · 面板和每一條都是看板共用的 fold:預設收起,有待確認的只在標題上亮 ⚠;他展開的那條,重畫後還開著。
#   · 英文答案一定附中文,使用者看到的、能改的是中文。他改了中文,
#     那條標「英文待重翻」(agent 填表或修改時照中文重翻、記回答案庫;不算使用者的 ⚠),還沒送出的表單標「雇主網頁待重打」。
#
# 檢查在副本上跑,自己用 /api/save 種兩張可投遞卡、一張已投遞卡和一條 zz_nat 推論,不依賴看板現在有什麼資料。
# 每一條開頭先等前一條的自動存檔送完、結尾也等,不然種資料會跟前一條還沒送出的存檔撞在一起。



def ans_cards(board):
    """種卡(直接寫副本的看板檔:投遞狀態只能靠事件改,看板存檔改不動):挑四張沒被封鎖的職缺,
    兩張 agent 已經填好、停著等你(投遞狀態 parked),一張已投出,一張讀過表單、agent 還沒填過;表單都有一欄指向 zz_nat。"""
    import board_doc as bd
    jobs = [j for j in bd.load(board)['data']['jobs'] if not j.get('bk')]
    ids = [j['id'] for j in jobs[:4]]

    def form(lock=False, why=False):
        f = {'plat': '測試', 'at': '2026-01-01', 'f': [{'q': 'What is your nationality?', 'src': 'bank', 'k': 'zz_nat'}]}
        if why:
            f['f'].append({'q': 'Why this role?', 'src': 'bank', 'k': 'zz_why'})
        if lock:
            f['lock'] = 1
        return f
    filled = {'stage': 'fill', 'at': '2026-01-01T00:00:00', 'issues': [], 'delivery': {'method': 'direct_upload'},
              'tab_id': '1'}     # 沒有那段對話的 id:叫不回同一隻 agent(要它改的那一條自己補)

    def mut(fb):
        fb[ids[0]] = {'app': 'ship', 'ds': 'parked', 'form': form(why=True), 'apply': dict(filled)}
        fb[ids[1]] = {'app': 'ship', 'ds': 'parked', 'form': form(), 'apply': dict(filled)}
        fb[ids[2]] = {'app': 'sent', 'ds': 'sent', 'sent_by': 'manual', 'sent_at': '2026-01-01', 'form': form(lock=True)}
        fb[ids[3]] = {'app': 'ship', 'form': form()}   # 第四張:讀過表單、agent 還沒填過(雇主網頁上什麼都還沒有)
    bd.set_fb(mut, live=board, by='board_check')
    return {'ids': ids}


ANS_PRE = {'ans_cards': ans_cards}

# 種資料:四張卡由 ans_cards 種好;答案庫加一條「我推論的」。
SEED = r"""
await T.idle();
var ids=P.ids;
var fb=await T.state();
var ans=(fb.__ans__||[]).filter(function(e){return !/^zz_/.test(e.k);});
ans.push({k:'zz_nat',q:'你的國籍(測試)',v:'Taiwan',zh:'台灣',why:'測試用的推論 '+Date.now(),inf:'2026-01-01'});
ans.push({k:'zz_empty',q:'空白測試',v:'',why:'',inf:'2026-01-01'});
ans.push({k:'zz_why',q:'為什麼對這個職位有興趣(測試)',v:'Because.',zh:'因為。',pj:1,pjw:'測試用',why:'',at:'2026-01-01'});   // 這缺專用,只有第一張在用   // 答案還空著:不給 ✓(一按就變成「都確認過了」)   // 每次內容都不同:版本號是內容雜湊,種回一模一樣的內容,頁面會以為沒變
// 兩張可投遞都是 agent 已經填好、停在送出前的樣子:確認的是那一頁,還沒填過的卡不給確認
// (真的送出要叫回填這張的那段對話,沒有就整筆作廢,由 fill.eligible 判斷)。
await T.put('__ans__',ans);
await T.resync();
document.querySelector('[data-tab="ship"]').click(); await T.idle();
[].slice.call(document.querySelectorAll('#app .cogrp')).forEach(function(d){if(!d.open)d.querySelector('summary').click();});
await T.idle();
var A=T.card(ids[0]), B=T.card(ids[1]);
if(!A||!B)return '找不到種下去的兩張測試卡';
var badge=function(){var w=document.querySelector('[data-tab="ship"] .warnn'); return w?(+w.textContent.replace(/\D/g,'')||0):0;};
var line=function(c){return c.querySelector('.fm-line');};
var row=function(k){return document.querySelector('#app .ansrow[data-k="'+(k||'zz_nat')+'"]');};
var openRow=async function(k){var r=row(k); if(!r.open){r.querySelector('summary').click(); await T.idle();} return row(k);};
var closeRow=async function(k){var r=row(k); if(r.open){r.querySelector('summary').click(); await T.idle();} return row(k);};
var shown=function(el){return !!el&&(el.checkVisibility?el.checkVisibility():el.offsetParent!==null);};   // 收起的 <details> 內容是 content-visibility 藏的,offsetParent 看不出來
var bad=[];
var done=async function(){await T.idle(); return bad.join('；');};
"""

ANS_CHECKS: list[tuple] = [
 ('答案一次確認完:一次一條,空的要寫才能確認,確認一條用到它的卡一起放行;分頁 ⚠ 跟著少', SEED + r"""
   var go=document.querySelector('#app [data-ansq]'); if(!go)return '可投遞有答案等他確認,卻沒有「▶ 答案一次確認完」';
   var errs=[]; window.addEventListener('error',function(ev){errs.push(ev.message);});
   // 還沒確認完就按「結束」:關掉後焦點回到開啟它的那顆(畫面重畫後的新按鈕),鍵盤使用者不用從頁首重找
   go.focus(); go.click(); await T.idle(); T.press('#rzmodal .ansq-box .rzm-x'); await T.idle();
   if(!(document.activeElement&&document.activeElement.matches&&document.activeElement.matches('[data-ansq]')))bad.push('按「結束」關掉後焦點沒回到開啟它的按鈕');
   go=document.querySelector('#app [data-ansq]');
   var b0=badge(); go.focus(); go.click(); await T.idle();
   var seen=0, skipped=0, key=function(k,mod){if(document.activeElement)document.activeElement.blur(); document.dispatchEvent(new KeyboardEvent('keydown',{key:k,bubbles:true,ctrlKey:!!mod}));};
   // 視窗裡就看得到、改得了共用／只給這個職缺(兩格分段切換):框裡先打字,切一次、切回來,打的字還在
   var m0=document.getElementById('rzmodal'), pj=m0&&m0.querySelector('[data-anspj][aria-pressed="false"]');
   if(!pj)bad.push('逐條確認視窗裡沒有共用／只給這個職缺的切換');
   else{var pk=pj.getAttribute('data-anspj'), was=pj.getAttribute('data-pjv')==='0', ta0=m0.querySelector('[data-ansqv]'), orig=ta0.value, typed='還沒確認的字 '+Date.now();
     if(document.activeElement!==ta0)bad.push('打開一條時焦點沒有在答案框裡(Enter 會確認還沒讀的答案)');
     ta0.value=typed; pj.click(); await T.idle();
     var pj2=document.querySelector('#rzmodal [data-anspj][aria-pressed="false"]');
     if(!pj2||(pj2.getAttribute('data-pjv')==='0')===was)bad.push('視窗裡按了共用／只給這個職缺沒有切過去');
     else{if((document.querySelector('#rzmodal [data-ansqv]')||{}).value!==typed)bad.push('切範圍把框裡還沒確認的字清掉了');
       document.querySelector('#rzmodal [data-ansqv]').value=orig; pj2.click(); await T.idle();}
     var pe=((await T.state()).__ans__||[]).filter(function(e){return e.k===pk;})[0]||{};
     if(!!pe.pj!==was)bad.push('切回來之後存的範圍不對');
     // 上一條:跳過一條再按上一條,回到剛才那一條
     var k0=document.querySelector('#rzmodal [data-ansqv]').getAttribute('data-ansqv');
     T.press('#rzmodal [data-ansq-skip]'); await T.idle();
     T.press('#rzmodal [data-ansq-prev]'); await T.idle();
     var kb=document.querySelector('#rzmodal [data-ansqv]');
     if(!kb||kb.getAttribute('data-ansqv')!==k0)bad.push('按「上一條」沒有回到剛才那一條');}
   for(var i=0;i<10;i++){var m=document.getElementById('rzmodal'); if(!m||m.style.display!=='flex'||!m.querySelector('[data-ansqv]'))break;
     var ta=m.querySelector('[data-ansqv]'), k=ta.getAttribute('data-ansqv'); seen++;
     // 不是這條要驗的就用鍵盤 → 跳過(鍵盤快速前進)
     if(!/^zz_/.test(k)){if(skipped++){T.press('#rzmodal [data-ansq-skip]'); await T.idle(); continue;}
       key('ArrowRight'); await T.idle();
       if((document.querySelector('#rzmodal [data-ansqv]')||{}).getAttribute&&document.querySelector('#rzmodal [data-ansqv]').getAttribute('data-ansqv')===k){bad.push('按 → 沒有跳到下一條'); break;}
       continue;}
     if(!ta.value.trim()){m.querySelector('[data-ansq-ok]').click(); await T.idle();
       if(document.querySelector('#rzmodal [data-ansqv]')!==ta&&document.querySelector('#rzmodal [data-ansqv]').getAttribute('data-ansqv')!==k)bad.push('空的答案沒寫就能確認');
       ta=document.querySelector('#rzmodal [data-ansqv]'); ta.value='測試答案';}
     // 單按 Enter 不確認(焦點掉到框外時多按一次就會確認下一條還沒讀的);Ctrl/⌘ + Enter 才確認
     key('Enter'); await T.idle();
     var kn=document.querySelector('#rzmodal [data-ansqv]'); if(!kn||kn.getAttribute('data-ansqv')!==k){bad.push('單按 Enter 就確認了'); break;}
     key('Enter',1); await T.idle();}
   if(!seen)bad.push('按了沒有出現第一條');
   var mm=document.getElementById('rzmodal'); if(mm&&mm.style.display==='flex')bad.push('全部確認完,視窗沒有自己關(剩:'+((mm.querySelector('.ansq-q')||{}).textContent||'')+')');
   await T.idle();
   var st=await T.state(), a=(st.__ans__||[]), g=function(k){return a.filter(function(e){return e.k===k;})[0]||{};};
   if(g('zz_nat').inf)bad.push('確認了,那一條還標著我推論的');
   var ub=document.querySelector('#snack.on .snack-undo');
   if(!ub||!/確認了/.test(T.snack()))bad.push('確認完沒有「確認了 N 條」的復原');
   if(!String(g('zz_empty').v||g('zz_empty').zh||'').trim())bad.push('空的那一條寫了答案沒存進去');
   A=T.card(ids[0]); B=T.card(ids[1]);
   [A,B].forEach(function(c,i){if(c&&!/答案都確認過了/.test((line(c)||{}).textContent||''))bad.push('確認完第 '+(i+1)+' 張卡還在等答案('+((line(c)||{}).textContent||'')+')');});
   if(errs.length)bad.push('頁面丟了例外:'+errs.join('|'));
   if(badge()>=b0)bad.push('分頁 ⚠ 沒有跟著少('+b0+' → '+badge()+')');
   // 按「復原」:這一輪確認的整批放回待確認
   if(ub){ub.click(); await T.idle();
     var st2=(await T.state()).__ans__||[], n2=st2.filter(function(e){return e.k==='zz_nat';})[0]||{};
     if(!n2.inf)bad.push('按了復原,確認過的那一條沒有放回待確認');}
   return await done();
 """, 'ans_cards'),
 ('答案庫:預設收起(有待確認也只在標題亮 ⚠),一條一行字,點了那一條才展開,✓ 不用展開就能按,重畫後展開的還開著', SEED + r"""
   var d=document.querySelector('#app .ans-d'); if(!d)return '看不到答案庫面板';
   if(d.open)bad.push('答案庫預設是開的(有待確認也只該在標題亮 ⚠,不該自動展開)');
   if(!/待你確認/.test(d.querySelector('summary').textContent))bad.push('收著的時候,標題上看不出有待確認');
   d.querySelector('summary').click(); await T.idle();
   var r=await closeRow(); if(!r)return bad.concat('找不到測試那一條').join('；');
   if([].slice.call(r.querySelectorAll('input,textarea')).some(shown))bad.push('沒點開的那一條看得到輸入框(收起時只該是一行字)');
   if(!shown(r.querySelector('summary [data-ansok]')))bad.push('待確認的那一條,收起時看不到 ✓');
   var hv=r.querySelector('summary .ans-hv'); if(!hv||hv.textContent!=='台灣')bad.push('英文答案收起時沒給他看中文('+(hv&&hv.textContent)+')');
   var re=row('zz_empty'); if(!re)bad.push('空白的那一條不見了');
   else{if(re.querySelector('[data-ansok]'))bad.push('答案還空著的那一條也給了 ✓');
     if(!/等你寫/.test(re.querySelector('summary').textContent))bad.push('答案還空著的那一條沒寫「等你寫」');}
   r=await openRow();
   if(!r.open||!shown(r.querySelector('[data-ansf="v"]')))bad.push('點了那一條,沒有展開出能改的欄位');
   var v=r.querySelector('[data-ansf="why"]'); v.dispatchEvent(new Event('change',{bubbles:true})); T.leave(v);   // 觸發一次重畫
   await T.idle();
   r=row(); if(!r||!r.open)bad.push('重畫之後,他展開的那一條被收起來了');
   r=await closeRow();
   if(r.open)bad.push('再點一次,沒有收起來');
   r.querySelector('summary [data-ansok]').click(); await T.idle();
   r=row(); if(!r||r.classList.contains('pend'))bad.push('在收起的那一列直接按 ✓,沒有確認');
   else if(r.open)bad.push('按 ✓ 順便把那一列打開了');
   return await done();
 """, 'ans_cards'),
 ('答案只在答案庫:卡上的表單只剩一行、沒有輸入框;按「去答案庫看」跳到那一條;按一次 ✓,用到它的每張卡一起算過', SEED + r"""
   [A,B].forEach(function(c,i){var l=line(c);
     if(!l)bad.push('第 '+(i+1)+' 張卡沒有表單那一行');
     else if(!/1 條答案等你確認/.test(l.textContent))bad.push('第 '+(i+1)+' 張卡沒說還有 1 條答案等他確認('+l.textContent+')');
     if(!T.absent('.fm-auto,details.fm-fold[open]',c))bad.push('第 '+(i+1)+' 張卡上還攤著表單欄位(答案只該在常用答案)');});
   var go=line(A)&&line(A).querySelector('[data-ansgo]');
   if(!go)bad.push('卡上沒有「去答案庫看」');
   else{go.click(); await T.idle();
     var d=document.querySelector('#app .ans-d'), r=row();
     if(!d||!d.open)bad.push('按「去答案庫看」,答案庫沒打開');
     else if(!r||!shown(r))bad.push('按「去答案庫看」,看不到那一條');
     else{var y=r.getBoundingClientRect().top; if(y<0||y>innerHeight)bad.push('按「去答案庫看」,沒捲到那一條');}}
   var b0=badge();
   row().querySelector('summary [data-ansok]').click(); await T.idle();
   A=T.card(ids[0]); B=T.card(ids[1]);
   [A,B].forEach(function(c,i){if(!/答案都確認過了/.test((line(c)||{}).textContent||''))bad.push('按一次 ✓ 之後,第 '+(i+1)+' 張卡還在等同一條答案');});
   if(badge()!==b0-1)bad.push('分頁 ⚠ 從 '+b0+' 變成 '+badge()+'(同一條答案兩張卡用,只該少 1 件)');
   var un=document.querySelector('#snack .snack-undo');
   if(!un)bad.push('按了 ✓ 沒有「復原」(手滑按錯要能收回)');
   else{un.click(); await T.idle();
     if(!row().classList.contains('pend'))bad.push('按了復原,那一條沒有回到等你確認');
     if(badge()!==b0)bad.push('按了復原,分頁 ⚠ 沒回到 '+b0);}
   return await done();
 """, 'ans_cards'),
 ('答案庫:他改值就是確認,agent 填好、還沒送出的表單標「雇主網頁待重打」,已投遞的、還沒填過的不標;表單在用的按刪除是「清掉答案」(下一輪 agent 代填),沒人用的真的刪,兩種都能復原', SEED + r"""
   var ad=document.querySelector('#app .ans-d'); if(!ad.open){ad.querySelector('summary').click(); await T.idle();}
   var r=await openRow(); var v=r.querySelector('[data-ansf="v"]'); if(!v)return '展開後找不到答案欄';
   T.type(v,'ROC'); v.dispatchEvent(new Event('change',{bubbles:true})); T.leave(v); await T.idle();
   await T.until(function(){return [T.card(ids[0]),T.card(ids[1])].every(function(c){return /待重打/.test((c&&line(c)||{}).textContent||'');});});
   if(row().classList.contains('pend'))bad.push('他改了值,那一條卻還標著「我推論的」');
   A=T.card(ids[0]); B=T.card(ids[1]);
   [A,B].forEach(function(c,i){if(!/待重打/.test((line(c)||{}).textContent||''))bad.push('第 '+(i+1)+' 張卡沒標「雇主網頁待重打」');});
   var st=await T.state();
   if(((st[ids[2]]||{}).form||{f:[]}).f.some(function(x){return x.refill;}))bad.push('已投遞的表單也被標了待重打');
   // 還沒填過的卡:雇主網頁上沒有舊答案,填的時候照新的填。以前也標,卡上變成「照新答案重填」,一堆卡叫他處理
   if(((st[ids[3]]||{}).form||{f:[]}).f.some(function(x){return x.refill;}))bad.push('agent 還沒填過的表單也被標了待重打');
   var D=T.card(ids[3]); if(D&&/重打|照新答案/.test(D.textContent))bad.push('agent 還沒填過的卡,寫了要照新答案重打/重填');
   if(((st.__ans__||[]).filter(function(e){return e.k==='zz_nat';})[0]||{}).v!=='ROC')bad.push('改的值沒存進答案庫');
   r=await openRow(); var cl=r.querySelector('[data-ansd]');
   if(!cl||!/清掉答案/.test(cl.textContent))bad.push('還沒送出的表單在用的那一條,按鈕沒寫「清掉答案」');
   else{cl.click(); await T.idle();
     // #314:清掉之後不叫他重寫,下一輪 agent 代填;要他處理的清單裡不出現這一條
     var sm=row().querySelector('summary').textContent, sn=(document.querySelector('#snack')||{}).textContent||'';
     if(/等你寫/.test(sm)||!/代填/.test(sm))bad.push('清掉答案後,那一條沒寫下一輪 agent 代填(寫成等你寫)');
     if(/等你重寫|等你寫/.test(sn)||!/代填/.test(sn))bad.push('清掉答案的提示還叫他重寫:'+sn.slice(0,60));
     A=T.card(ids[0]); if(/等你確認/.test((line(A)||{}).textContent||''))bad.push('清掉答案後,卡上還叫他處理那一題');
     var zz=((await T.state()).__ans__||[]).filter(function(e){return e.k==='zz_nat';})[0]||{};
     if(!zz.redo||zz.at||zz.v)bad.push('清掉答案後存的不是「等 agent 代填」:'+JSON.stringify(zz).slice(0,80));
     var cu=document.querySelector('#snack .snack-undo');
     if(!cu)bad.push('清掉答案之後沒有「復原」');
     else{cu.click(); await T.idle();
       if(((await T.state()).__ans__||[]).filter(function(e){return e.k==='zz_nat';})[0].v!=='ROC')bad.push('按了復原,答案沒回來');}}
   document.querySelector('#app [data-ansadd]').click(); await T.idle();
   var q=document.activeElement; if(!q||!q.matches('.ans-q'))return bad.concat('按新增之後,游標沒到新那一條的問題欄').join('；');
   var nk=q.getAttribute('data-ansk'); T.type(q,'zz 測試新增'); T.leave(q); await T.idle();
   var del=row(nk)&&row(nk).querySelector('[data-ansd]');
   if(!del)bad.push('沒人用的那一條沒有刪除');
   else{del.click(); await T.idle();
     if(row(nk))bad.push('按了刪除,那一條還在');
     var un=document.querySelector('#snack .snack-undo');
     if(!un)bad.push('刪掉之後沒有「復原」');
     else{un.click(); await T.idle(); if(!row(nk))bad.push('按了復原,那一條沒有回來');
       else{row(nk).querySelector('[data-ansd]').click(); await T.idle();}}}
   document.querySelector('[data-tab="sent"]').click(); await T.idle();
   [].slice.call(document.querySelectorAll('#app .cogrp')).forEach(function(d){if(!d.open)d.querySelector('summary').click();});
   await T.idle();
   var C=T.card(ids[2]), cl=C&&line(C);
   if(!cl)bad.push('已投遞的卡看不到表單那一行');
   else{if(!/送出/.test(cl.textContent)||/⚠|待重打/.test(cl.textContent))bad.push('已投遞的卡那一行不對('+cl.textContent+')');
     if(C.querySelector('.ans-t,.fm-q'))bad.push('已投遞的卡上還攤著表單內容');}
   document.querySelector('[data-tab="ship"]').click();
   return await done();
 """, 'ans_cards'),
 ('答案庫:英文答案展開後中文在前、可以改;他改了中文,英文標「待重翻」、不算他的 ⚠,還沒送出的表單標待重打', SEED + r"""
   var ad=document.querySelector('#app .ans-d'); if(!ad.open){ad.querySelector('summary').click(); await T.idle();}
   var r=await openRow(), z=r.querySelector('[data-ansf="zh"]'), v=r.querySelector('[data-ansf="v"]');
   if(!z||!v)return '英文答案展開後沒有中文、英文兩格';
   if(z.compareDocumentPosition(v)&Node.DOCUMENT_POSITION_PRECEDING)bad.push('中文不在英文前面');
   var b0=badge();
   T.type(z,'中華民國'); z.dispatchEvent(new Event('change',{bubbles:true})); T.leave(z); await T.idle();
   // 卡片那一行是離開輸入框 0.45 秒後才就地重畫(免得吃掉他下一下點擊);等它畫好再看
   await T.until(function(){return [T.card(ids[0]),T.card(ids[1])].every(function(c){return /待重打/.test((c&&line(c)||{}).textContent||'');});});
   r=row();
   if(r.classList.contains('pend'))bad.push('他改了中文,那一條還算在等他');
   if(!/英文待重翻/.test(r.querySelector('summary').textContent))bad.push('改了中文,看不出英文要我重翻');
   if(badge()!==b0-1)bad.push('分頁 ⚠ 從 '+b0+' 變成 '+badge()+'(改中文就是確認,「待重翻」是我的事,不算他的)');
   A=T.card(ids[0]); B=T.card(ids[1]);
   [A,B].forEach(function(c,i){if(!/待重打/.test((line(c)||{}).textContent||''))bad.push('第 '+(i+1)+' 張卡沒標「雇主網頁待重打」');});
   var e=((await T.state()).__ans__||[]).filter(function(x){return x.k==='zz_nat';})[0]||{};
   if(e.zh!=='中華民國'||e.tr!==1||e.inf)bad.push('存下來的不對(zh='+e.zh+' tr='+e.tr+' inf='+e.inf+')');
   return await done();
 """, 'ans_cards'),
 ('答案庫:每條分「共用」和「這缺專用」,按一下切換、可以復原;這缺專用的排在那個職缺底下,標題連到 JD', SEED + r"""
   var ad=document.querySelector('#app .ans-d'); if(!ad.open){ad.querySelector('summary').click(); await T.idle();}
   var dn=document.querySelector('#app .ans-done'); if(dn&&!dn.open){dn.querySelector('summary').click(); await T.idle();}
   var w=row('zz_why'); if(!w)return '找不到這缺專用的測試那一條';
   var chip=w.querySelector('summary [data-anspj]');
   if(!chip||!/這缺專用/.test(chip.textContent))bad.push('這缺專用的那一條沒有標「這缺專用」');
   var g=w.closest('.ans-jgrp'), a=g&&g.querySelector('.ans-qgrp-h a.jd-link');
   if(!a||a.getAttribute('href')!==ids[0])bad.push('這缺專用的那一條沒有排在它的職缺底下、連到那個 JD');
   if(!shown(row('zz_nat').querySelector('summary [data-anspj]')))bad.push('共用的那一條看不到「共用」那顆');
   chip.click(); await T.idle();
   w=row('zz_why');
   if(w.open)bad.push('按那顆切換,順便把那一列打開了');
   if(!/共用/.test(w.querySelector('summary [data-anspj]').textContent)||w.closest('.ans-jgrp'))bad.push('按了之後沒有變成共用');
   var un=document.querySelector('#snack .snack-undo');
   if(!un)bad.push('切換之後沒有「復原」');
   else{un.click(); await T.idle();
     var e=((await T.state()).__ans__||[]).filter(function(x){return x.k==='zz_why';})[0]||{};
     if(e.pj!==1||e.pjw!=='測試用')bad.push('按了復原,沒回到這缺專用和我的理由');}
   return await done();
 """, 'ans_cards'),
 ('代投:答案都確認過才有「✅ 核准送出」;核准後可以復原;核准有效才會送,送出後搬到已投遞並鎖表單;核准後答案一改就作廢', SEED + r"""
   var ab=function(c){return c&&c.querySelector('[data-approve]');};
   if(!document.querySelector('#applybar [data-applyrun="fill"]'))bad.push('可投遞那一頁最上面沒有「讓 agent 填表單」');
   if(ab(A)||ab(B))bad.push('還有答案等他確認,卡上就出現了核准送出');
   var ad=document.querySelector('#app .ans-d'); if(!ad.open){ad.querySelector('summary').click(); await T.idle();}
   row().querySelector('summary [data-ansok]').click(); await T.idle();
   A=T.card(ids[0]); B=T.card(ids[1]);
   if(!ab(A)||!ab(B))return bad.concat('答案都確認過了,卡上還是沒有核准送出').join('；');
   ab(B).click(); await T.idle();
   var un=document.querySelector('#snack .snack-undo');
   if(!un)bad.push('按了核准送出沒有「復原」');
   else{un.click(); await T.idle();
     var s1=await T.state();
     if((s1[ids[1]]||{}).approve)bad.push('按了復原,核准還在');
     if(!await T.stays(async function(){return ((await T.state())[ids[1]]||{}).app==='ship';},9500))bad.push('按了復原,還是送出去了');}
   // 核准後有 8 秒可以反悔,之後才真的送出(副本跑 job_fake):等它真的搬到已投遞,不乾等 14 秒
   B=T.card(ids[1]); ab(B).click();
   await T.until(async function(){var b=(await T.state())[ids[1]]||{}; return b.app==='sent'&&(b.form||{}).lock;},25000);
   var s2=await T.state(), b2=s2[ids[1]]||{};
   if(b2.app!=='sent'||!(b2.form||{}).lock)bad.push('核准之後沒有送出、搬到已投遞(app='+b2.app+')');
   await T.resync();
   document.querySelector('[data-tab="ship"]').click(); await T.idle();
   [].slice.call(document.querySelectorAll('#app .cogrp')).forEach(function(d){if(!d.open)d.querySelector('summary').click();});
   await T.idle(); A=T.card(ids[0]);
   if(!ab(A))return bad.concat('第一張卡的核准送出不見了').join('；');
   var aa=ab(A); aa.click(); await T.idle();
   // 不按復原,直接改答案:核准要作廢,時間到了也不能送
   ad=document.querySelector('#app .ans-d'); if(!ad.open){ad.querySelector('summary').click(); await T.idle();}
   var r=await openRow(), v=r.querySelector('[data-ansf="v"]'); T.type(v,'ROC');
   v.dispatchEvent(new Event('change',{bubbles:true})); T.leave(v); await T.idle();
   var res=await fetch('/api/run/apply',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({stage:'submit',url:ids[0]})});
   if(res.status!==400)bad.push('核准之後答案改過,伺服器還是讓它送出(HTTP '+res.status+')');
   if(!await T.stays(async function(){return ((await T.state())[ids[0]]||{}).app!=='sent';},9000))bad.push('核准之後答案改過,還是被送出去了');
   var s3=await T.state();
   if((s3[ids[0]]||{}).ds==='confirmed')bad.push('核准之後答案改過,確認還在');
   A=T.card(ids[0]); if(A&&!/答案改過|確認失效/.test(A.textContent))bad.push('確認送出作廢了,卡上沒說');
   return await done();
 """, 'ans_cards'),
 ('頁面不見了(agent 的 Chrome 關過):卡上、「🚀 填表進度」、要你處理的都不給 👀、不給「要 agent 改」,主按鈕是重填', SEED + r"""
   await T.ds(ids[1],[['page_lost',{issues:['填好的那一頁不見了(agent 的 Chrome 關掉或重開過),要重填']}]]);   // Chrome 關過
   await T.resync();
   document.querySelector('[data-tab="ship"]').click(); await T.idle();
   [].slice.call(document.querySelectorAll('#app .cogrp')).forEach(function(d){if(!d.open)d.querySelector('summary').click();});
   await T.idle(); B=T.card(ids[1]);
   if(!B)return '找不到第二張測試卡';
   if(B.querySelector('[data-livego]'))bad.push('頁面不見了,卡上還有 👀');
   if(B.querySelector('[data-applyfixopen]'))bad.push('頁面不見了,卡上還能叫 agent 在那一頁改');
   if(!B.querySelector('[data-runone^="apply|"]')&&!/自動重填/.test(B.textContent))bad.push('頁面不見了,卡上沒有重填(也沒寫會自動重填)');
   var fl=document.getElementById('filllistbar');
   if(fl&&[].slice.call(fl.querySelectorAll('[data-livego]')).some(function(x){return x.getAttribute('data-livego')===ids[1];}))bad.push('「🚀 填表進度」上頁面不見了的那張還有 👀');
   if([].slice.call(document.querySelectorAll('.todo [data-livego]')).some(function(x){return x.getAttribute('data-livego')===ids[1];}))bad.push('要你處理的那一條還有 👀');
   return await done();
 """, 'ans_cards'),
 ('代投修改:agent 填好的卡有「👀 看現在的頁面」和「✏️ 要 agent 改」;答案改過、網頁待重打時藏起核准;寫一句話交給同一隻 agent,改好了才又能核准', SEED + r"""
   var ab=function(c){return c&&c.querySelector('[data-approve]');};
   var ad=document.querySelector('#app .ans-d'); if(!ad.open){ad.querySelector('summary').click(); await T.idle();}
   row().querySelector('summary [data-ansok]').click(); await T.idle();
   // 第二張:agent 填好了(有那段對話的 id),之後他改了答案,網頁待重打。對話 id 只能靠填表那一輪記(事件):重填一次
   var rec={stage:'fill',at:'2026-01-01T00:00:00',issues:[],tab_id:'1',session:'S-test',where:'chrome',delivery:{method:'direct_upload'}};
   await T.ds(ids[1],[['page_lost',{issues:['x']}],['fill_start',{apply:{stage:'fill',at:rec.at,issues:[]}}],['fill_ok',{apply:rec}]]);
   var s0=await T.state(), m=s0[ids[1]];
   // 答案改了:看板送 {refill:答案鍵},伺服器在鎖內標在現在那份表單上(表單只有後台寫,#308)
   await T.save([{refill:m.form.f[0].k}]);
   await T.resync();
   document.querySelector('[data-tab="ship"]').click(); await T.idle();
   [].slice.call(document.querySelectorAll('#app .cogrp')).forEach(function(d){if(!d.open)d.querySelector('summary').click();});
   await T.idle(); B=T.card(ids[1]);
   if(!B)return '找不到第二張測試卡';
   if(!B.querySelector('.ap-shot[data-livego]'))bad.push('agent 填好的卡沒有「👀 看現在的頁面」');
   if(ab(B))bad.push('網頁待重打,卡上還是有核准送出(他會核准到跟答案庫不一樣的那一頁)');
   var fo=B.querySelector('[data-applyfixopen]');
   if(!fo||!/1 欄/.test(fo.textContent))return bad.concat('沒有「✏️ 要 agent 改(1 欄…)」').join('；');
   fo.click(); await T.idle(); B=T.card(ids[1]);
   var note=B.querySelector('[data-applynote]');
   if(!shown(note))return bad.concat('按了「要 agent 改」看不到寫話的格子').join('；');
   note.value='電話少一碼'; B.querySelector('[data-applyfix]').click();
   await T.until(async function(){var b=(await T.state())[ids[1]]||{};
     return (b.apply||{}).stage==='fix'&&!((b.form||{}).f||[]).some(function(x){return x.refill;});},25000);
   await T.resync();
   var s1=await T.state(), b1=s1[ids[1]]||{};
   if(((b1.apply||{}).stage)!=='fix')bad.push('交給 agent 之後沒有跑修改(apply.stage='+((b1.apply||{}).stage)+')');
   if((b1.form.f||[]).some(function(x){return x.refill;}))bad.push('改好了,待重打的標記還在');
   // 資料先寫進看板、那一輪才收尾;頁面要等「正在改」結束才會放出核准鈕。等它,不乾等 9 秒。
   await T.until(async function(){
     document.querySelector('[data-tab="ship"]').click(); await T.idle();
     [].slice.call(document.querySelectorAll('#app .cogrp')).forEach(function(d){if(!d.open)d.querySelector('summary').click();});
     await T.idle(); B=T.card(ids[1]); if(ab(B))return true;
     await T.resync(); return false;},20000);
   if(!ab(B))bad.push('agent 改好了,卡上沒有回到可以核准');
   var r=await fetch('/api/run/apply',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({stage:'fix',url:ids[0],note:'x'})});
   if(r.status!==400)bad.push('沒有 agent 填過的卡也讓它跑修改(HTTP '+r.status+';叫不回同一隻 agent)');
   return await done();
 """, 'ans_cards'),
 ('每一頁只放那一階段的東西:找新職缺只在找職缺的分頁;已投遞有「📬 查回音」;可投遞「要你處理的」點名字會跳到那張卡', SEED + r"""
   var vis=function(id){var el=document.getElementById(id); return !!el&&el.style.display!=='none'&&el.offsetHeight>0;};
   var go=async function(t){document.querySelector('[data-tab="'+t+'"]').click(); await T.idle();};
   await go('none'); if(!vis('findbar'))bad.push('待評估那頁看不到找新職缺');
   await go('sent'); if(vis('findbar'))bad.push('已投遞那頁還有找新職缺');
   if(vis('cutbar'))bad.push('已投遞那頁還有切角');
   if(!document.querySelector('#replybar [data-replyrun]'))bad.push('已投遞那頁沒有「📬 查回音」');
   await go('ship'); if(vis('findbar'))bad.push('可投遞那頁還有找新職缺');
   var li=document.querySelector('#app .todo [data-todogo]');
   if(!li)bad.push('可投遞有答案等他確認,卻沒有「這一頁要你處理的」');
   else{var id=li.getAttribute('data-todogo'); li.click(); await T.idle();
     var card=document.querySelector('article[data-fid="'+CSS.escape(id)+'"]');
     if(!card||!shown(card))bad.push('點「要你處理的」那一條,沒有跳到那張卡');}
   return await done();
 """, 'ans_cards'),
 ('agent 回報:每一頁最上面、預設收起,標題亮待處理件數;每一頁都列全部(這一頁有關的排前面,別頁的有「去那一頁」);要他處理的附點得開的那一頁;按「處理好了」會收進已處理,可以復原', r"""
   await T.idle();
   var jobs=JSON.parse(document.getElementById('data-jobs').textContent).jobs.filter(function(j){return !j.bk;});
   var longMsg='完整回報:'+Array(50).join('這是一段很長的說明。')+'尾端識別字';
   var box=[{id:'rzz1',at:'2026-01-01T09:10:00',from:'代投',msg:'測試:被網站的機器人驗證擋住 '+Date.now(),need:'測試用',n:1,url:'https://example.com/login'},   // 代投的回報屬於可投遞那一頁
            // agent 自己寫、沒有程式自己截的那一頁:列出來但標缺證據,不算要他處理、不寫「你要做的」(#315)
             {id:'rzz2',at:'2026-01-01T09:01:00',from:'查回音',msg:longMsg,need:'去登入信箱',n:1,agent:true,noev:'這一輪沒有程式自己截的那一頁'},
             {id:'rzz3',at:'2026-01-01T09:02:00',from:'平台履歷同步',msg:'測試:平台要登入 '+Date.now(),need:'去登入平台',n:1,agent:true,noev:'這一輪沒有程式自己截的那一頁'}];
   for(var bi=0;bi<5;bi++){
     box.push({id:'rzztodo'+bi,at:'2026-01-01T09:03:0'+bi,from:'代投',msg:'測試:待處理 '+bi,need:'待處理事項 '+bi,n:1,url:'https://example.com/login'});
     box.push({id:'rzzinfo'+bi,at:'2026-01-01T09:04:0'+bi,from:'查回音',msg:bi===0?longMsg:'測試:結果 '+bi,info:true,n:bi===0?5:1});
   }
   [['constructor','ctor'],['__proto__','proto']].forEach(function(x){
     for(var i=1;i<=2;i++)box.push({id:'rzz'+x[1]+i,at:'2026-01-01T09:05:0'+i,from:x[0],msg:'測試:來源 '+x[0],info:true,n:1});
   });
   await T.put('__inbox__',box);
   await T.resync();
   // 首頁以外的分頁,回報收在「要你處理」那一行後面,打開才看得到(#637)
   var ship=async function(){document.querySelector('[data-tab="ship"]').click(); await T.idle();
     var w=document.querySelector('#topbars .wait-d'); if(w&&!w.open){T.press('#topbars .wait-d>summary'); await T.idle();}};
   await ship();
   var bad=[], d=document.querySelector('#inboxbar details.inbox-d');
   if(!d)return '頁面最上面看不到 agent 回報';
   if(d.open)bad.push('agent 回報預設是開的');
   if(!/6 件要你做/.test(d.querySelector('summary').textContent))bad.push('標題看不出有 6 件要他處理(缺證據的那則不算)');
   if(!/2 件沒附截圖/.test(d.querySelector('summary').textContent))bad.push('標題沒寫有 2 件沒附截圖');
   var r2=document.querySelector('#inboxbar [data-ib="rzz2"]');
   // 要他處理的回報一定附他要去的那一頁(#389):標題列就點得開,開新分頁
   var link=document.querySelector('#inboxbar [data-ib="rzz1"] summary a[href="https://example.com/login"]');
   if(!link||link.target!=='_blank')bad.push('要他處理的回報沒附點得開的那一頁');
    if(link&&!/example\.com/.test(link.textContent))bad.push('回報沒有顯示要處理的網站');
   if(!r2)bad.push('缺證據的回報沒列出來');
   else{if(/你要做的/.test(r2.textContent))bad.push('缺證據的回報還寫「你要做的」');
     // 沒附截圖的收在最後一個子開合,標題寫原因
     var nvf=r2.closest('details.ib-noev');
     if(!nvf||!/沒附截圖/.test(nvf.querySelector('summary').textContent))bad.push('缺證據的回報沒收進「沒附截圖,先別照做」');
     var r1=document.querySelector('#inboxbar [data-ib="rzz1"]');
     if(r1&&(r1.compareDocumentPosition(r2)&Node.DOCUMENT_POSITION_PRECEDING))bad.push('沒附截圖的排在要你做的前面');
     // 每則有看板現成的重跑入口:查回音的是「查應徵進度」;平台履歷同步的是「全部同步」,按下去真的開始同步
     if(!/查應徵進度/.test((r2.querySelector('[data-ibrerun^="replies"]')||{}).textContent||''))bad.push('查回音那則沒附「查應徵進度」');
     var before=await fetch('/api/rev').then(function(x){return x.json();}), old=(before.sync||{}).t0||0;
     if(!document.querySelector('#inboxbar [data-ib="rzz3"] [data-ibrerun="sync"]'))bad.push('平台履歷同步那則沒附「全部同步」');
     else{T.press('#inboxbar [data-ib="rzz3"] [data-ibrerun="sync"]');
       var sy=await T.until(async function(){var r=await fetch('/api/rev').then(function(x){return x.json();});
         return r.sync&&r.sync.t0>old&&['done','nothing','incomplete'].indexOf(r.sync.phase)>=0?r.sync:null;},15000);
       if(!sy)bad.push('按了回報裡的「全部同步」沒有開始同步');}}
   document.querySelector('[data-tab="none"]').click(); await T.idle();
   // 要他處理的事不能藏在別的分頁:待評估那頁也要看得到代投的回報,而且有一顆直接去「可以投了」
   // 首頁:「要你處理」那一列直接寫這件回報要做什麼(測試用),下面回報的標題不再重複件數
   var dn=document.querySelector('#inboxbar details.inbox-d'), wt=document.querySelector('#waitbar [data-openinbox]');
   if(!dn||!wt||!/測試用/.test(wt.textContent))bad.push('在待評估那頁看不到代投的回報要做什麼(要點到可以投了才看得到)');
   else{if(/件要你做/.test(dn.querySelector('summary').textContent))bad.push('首頁回報標題又寫了一次件數');
     T.press('#waitbar [data-openinbox]'); await T.idle();
     if(!dn.open||!document.querySelector('#inboxbar details[data-ib="rzz1"]').open)bad.push('按「要你處理」那一件,沒有打開那一則回報');
     var rn=document.querySelector('#inboxbar [data-ib="rzz1"]');
     var go=rn&&rn.querySelector('[data-inboxtab="ship"]');
     if(!go)bad.push('別頁的回報沒有「去可以投了」');
     else{go.click(); await T.idle(); if(!document.querySelector('#tabs [data-tab="ship"].on'))bad.push('按了「去那一頁」沒有到可以投了');}}
   await ship();
   if(!document.querySelector('#inboxbar details.inbox-d'))bad.push('回到可投遞,agent 回報不見了');
   d=document.querySelector('#inboxbar details.inbox-d'); d.querySelector('summary').click(); await T.idle();
   var todoRows=[].slice.call(document.querySelectorAll('#inboxbar [data-ib^="rzztodo"]'));
   if(todoRows.length!==5)bad.push('五件要你做的沒有全部露出來');
   todoRows.forEach(function(r){if(r.closest('.ib-grp')||r.closest('.ib-more'))bad.push('要你做的被收進結果分組或「再看」');});
   var firstInfo=document.querySelector('#inboxbar [data-ib="rzzinfo4"]'), lastInfo=document.querySelector('#inboxbar [data-ib="rzzinfo0"]');
   if(!firstInfo||!firstInfo.closest('.ib-grp'))bad.push('結果沒有按來源分組');
   else if(firstInfo.closest('details.ib-more'))bad.push('結果分組前三則沒有直接露出');
   if(!lastInfo||!lastInfo.closest('details.ib-more'))bad.push('結果分組第四則起沒有收進「再看」');
   [['constructor',['rzzctor1','rzzctor2']],['__proto__',['rzzproto1','rzzproto2']]].forEach(function(x){
     var rows=x[1].map(function(id){return document.querySelector('#inboxbar [data-ib="'+id+'"]');});
     var group=rows[0]&&rows[0].closest('.ib-grp'), heading=group&&group.querySelector('.ib-gh');
     if(!group||rows.some(function(r){return !r||r.closest('.ib-grp')!==group;})||
        group.querySelectorAll('[data-ib="'+x[1][0]+'"],[data-ib="'+x[1][1]+'"]').length!==2||
        !heading||heading.textContent.replace(/\s+/g,' ').trim()!==x[0]+' 2')bad.push('來源「'+x[0]+'」沒有正確分成 2 則的獨立組');
   });
   var preview=lastInfo&&lastInfo.querySelector('summary .ib-msg');
   if(!preview||preview.textContent.length>120||preview.textContent.indexOf('尾端識別字')>=0)bad.push('收著的回報沒有截短到 120 字內');
   // 重複次數放在會被兩行截斷的摘要外面:摘要再長,收著時也一定看得到
   if(lastInfo){var more=lastInfo.closest('details.ib-more'); if(more)more.open=true;
     var lsm=lastInfo.querySelector('summary'), cnt=[].filter.call(lsm.querySelectorAll('.ans-use'),function(x){return x.textContent.trim()==='×5';})[0];
     if(!cnt||cnt.closest('.ans-hq')||cnt.offsetHeight<1||cnt.getBoundingClientRect().bottom>lsm.getBoundingClientRect().bottom+1)bad.push('長摘要的回報收著時看不到「×5」(放在會被截斷的摘要裡)');
     lsm.click(); await T.idle();
     var full=lastInfo.querySelector('.ib-full');
     if(!full||full.textContent!==longMsg||full.offsetHeight<1)bad.push('打開回報後看不到完整原文');
     // 打開後全文取代摘要:同一段字、時間都只出現一次(看得到的字,不算被藏起來的)
     var cnt1=function(el,t){var n=0,w=document.createTreeWalker(el,NodeFilter.SHOW_TEXT),x; while((x=w.nextNode()))if(x.parentElement.getClientRects().length)n+=x.nodeValue.split(t).length-1; return n;};
     if(cnt1(lastInfo,'完整回報:')!==1)bad.push('打開長回報後,同一段字出現 '+cnt1(lastInfo,'完整回報:')+' 次(摘要沒讓位給全文)');
     if(cnt1(lastInfo,'01-01 09:04')!==1)bad.push('打開長回報後,時間出現 '+cnt1(lastInfo,'01-01 09:04')+' 次');
     // 全文在開合的內容裡:點全文不會收起來,而且選得起來、複製得到(標題列不能選字,點一下還會收起來)
     var selectable=async function(row,fullEl,label){
       if(fullEl.closest('summary'))bad.push(label+'的全文放在標題列裡(點一下會收起來,也選不起來)');
       for(var up=row.parentElement;up;up=up.parentElement)if(up.tagName==='DETAILS')up.open=true;   // 外層收著的話整塊不顯示,選字量不到
       await T.idle(); fullEl.click(); await T.idle();
       if(!row.open||fullEl.offsetHeight<1)bad.push('點開'+label+'後在全文上點一下,這則收起來了');
       var sel=window.getSelection(), rg=document.createRange(); rg.selectNodeContents(fullEl); sel.removeAllRanges(); sel.addRange(rg);
       if(getComputedStyle(fullEl).userSelect==='none'||sel.toString().replace(/\s+/g,'')!==fullEl.textContent.replace(/\s+/g,''))bad.push(label+'的全文選不起來');
       sel.removeAllRanges();};
     await selectable(lastInfo,lastInfo.querySelector('.ib-full'),'一般回報');
     var shortRow=document.querySelector('#inboxbar [data-ib="rzzinfo1"]');
     if(shortRow){var smore=shortRow.closest('details.ib-more'); if(smore)smore.open=true;
       shortRow.querySelector('summary').click(); await T.idle();
       if(cnt1(shortRow,'測試:結果 1')!==1)bad.push('打開短回報後,同一段字出現 '+cnt1(shortRow,'測試:結果 1')+' 次');
       if(cnt1(shortRow,'01-01 09:04')!==1)bad.push('打開短回報後,時間出現 '+cnt1(shortRow,'01-01 09:04')+' 次');}
     else bad.push('找不到短回報那一則');}
   var nv2=document.querySelector('#inboxbar [data-ib="rzz2"]'), nv3=document.querySelector('#inboxbar [data-ib="rzz3"]');
   if(!nv2||!(nv2.querySelector('.ib-meta')||{}).textContent.includes('·'))bad.push('沒附截圖區第一則沒有來源');
   if(!nv3||!(nv3.querySelector('.ib-meta')||{}).textContent.includes('·'))bad.push('沒附截圖區第二則沒有來源');
   var nvPreview=nv2&&nv2.querySelector('summary .ib-msg'), nvDetail=nv2&&nv2.querySelector('details.ib-nv-detail');
   if(!nvPreview||nvPreview.textContent.length>120||nvPreview.textContent.indexOf('尾端識別字')>=0)bad.push('沒附截圖的回報收著時沒有截短到 120 字內');
   if(nv2){var parentNoev=nv2.closest('details.ib-noev'); if(parentNoev)parentNoev.open=true;
     if(!nvDetail)bad.push('沒附截圖的回報無法單獨展開');
     else{nvDetail.open=true; var nvFull=nvDetail.querySelector('.ib-full');
       if(!nvFull||nvFull.textContent!==longMsg||nvFull.offsetHeight<1)bad.push('展開沒附截圖回報後看不到完整原文');
       if(cnt1(nv2,'完整回報:')!==1)bad.push('展開沒附截圖回報後,同一段字不只出現一次');
       if(cnt1(nv2,'01-01 09:01')!==1)bad.push('展開沒附截圖回報後,時間不只出現一次');
       await selectable(nvDetail,nvFull,'沒附截圖的回報');}}
   if(nv2){var nvs=getComputedStyle(nv2);
     if(nvs.borderRadius!=='0px'||nvs.marginBottom!=='0px'||nvs.boxShadow!=='none')bad.push('沒附截圖的回報套用了卡片樣式');}
   var group=document.querySelector('#inboxbar .ib-grp');
   if(group){var probe=document.createElement('div'); probe.style.paddingLeft='var(--space-12)'; document.body.appendChild(probe);
     var expected=getComputedStyle(probe).paddingLeft, actual=getComputedStyle(group).paddingLeft; probe.remove();
     if(actual!==expected)bad.push('來源分組的左內距沒有使用 --space-12');}
   var r=document.querySelector('#inboxbar [data-ib="rzz1"]'); if(!r)return bad.concat('找不到那一則回報').join('；');
   r.querySelector('summary').click(); await T.idle();
   r.querySelector('[data-inboxdone]').click(); await T.idle();
   var st=await T.state(), it=(st.__inbox__||[]).filter(function(x){return x.id==='rzz1';})[0]||{};
   if(!it.done)bad.push('按了處理好了,沒有存下來');
   var un=document.querySelector('#snack .snack-undo');
   if(!un)bad.push('處理好了沒有「復原」');
   else{un.click(); await T.idle(); st=await T.state(); it=(st.__inbox__||[]).filter(function(x){return x.id==='rzz1';})[0]||{};
     if(it.done)bad.push('按了復原,還是標成處理好了');}
   await T.idle();
   return bad.join('；');
 """),
]


CHECKS=CHECKS+ANS_CHECKS

def external_write(board):
    """模擬 cut_tailor/custom_queue 那種不經過伺服器、直接寫檔的改動。"""
    import board_doc as bd
    d=bd.load(board); fb=json.loads(d['fb'])
    # 挑一張還沒標過的;前面的檢查可能把每一張都碰過(留下空的標記),那就挑一張不是 grow、不在管線裡的
    fid=next((j['id'] for j in d['data']['jobs'] if not fb.get(j['id'])),None) or \
        next(j['id'] for j in d['data']['jobs']
             if (fb.get(j['id']) or {}).get('s')!='grow' and not (fb.get(j['id']) or {}).get('app'))
    bd.set_fb(lambda f: f.__setitem__(fid,{'s':'grow'}), live=board)
    return {'fid':fid}

def bank_scripts(board):
    """示範題庫的稿子都沒有子題、也只有一版:頭兩題換成有子題的、有兩版的,點子題和換版那兩段才驗得到。"""
    import board_doc as bd
    def seed(data, _fb):
        parts, versions = data['bank']['items'][:2]
        parts.update(b=[['s', ['第一段(檢查用)。', '第二段(檢查用)。']]], picks=[['開場', [1]], ['收尾', [2]]])
        versions.update(b=[['h', '60 秒'], ['s', ['短的那一版(檢查用)。']], ['h', '90 秒'], ['s', ['長的那一版(檢查用)。']]], picks=[])
    bd.set_data(seed, live=board)
    return {}

VERIFY_CHECKS: list[tuple] = [
 ('驗收重跑之後頁面自己跟上,沒過的原因直接寫在卡上',"""
   if(!P.fid)return '副本上沒有種好的卡';
   await T.resync();
   document.querySelector('[data-tab="ready"]').click();
   var hs=document.querySelectorAll('#app .cohead'), c=null;
   for(var i=0;i<hs.length&&!c;i++){hs[i].click(); c=T.card(P.fid); if(!c)hs[i].click();}
   var bad=[];
   if(!c)bad.push('找不到那張卡');
   else{var b=c.querySelector('.stage-blocked');
     if(!b)bad.push('驗收重跑出了問題,卡上沒顯示(頁面停在舊的驗收結果)');
     else if(b.textContent.indexOf('測試用的原因')<0)bad.push('卡上只寫驗收未通過,看不到原因');}
   document.querySelector('[data-tab="none"]').click();
   return bad.join('；');
 """, 'status_issue'),
]
# 捲下去會切成「已捲動」(回頂鈕出現)。以前分頁列跟著縮成一行,縮了頁面變矮 → 捲動錨定把位置往回推 → 又判成該展開……
# 頁面只比畫面長一點點時一秒來回 60 次。現在分頁列不縮了,這條守住「切換不改頁面高度、不來回閃」。
SCROLL_CHECKS: list[tuple] = [
 ('捲下去切成已捲動不改頁面高度:頁面只比畫面長一點點時也不會來回閃',"""
   document.querySelector('[data-tab="none"]').click(); await T.idle();
   window.scrollTo(0,0); document.body.classList.remove('scrolled'); await T.idle();
   var pad=document.createElement('div'); document.getElementById('app').appendChild(pad);
   // 用 body 量內容高度:頁面比畫面短時 documentElement.scrollHeight 會等於畫面高度,差就變 0,補 280 還是捲不動
   var room=document.body.offsetHeight-window.innerHeight; pad.style.height=Math.max(0,280-room)+'px';
   await T.idle();
   var h0=document.documentElement.scrollHeight;
   var n=0, mo=new MutationObserver(function(){n++;}); mo.observe(document.body,{attributes:true,attributeFilter:['class']});
   window.scrollTo(0,200); await T.stays(function(){return n<=2;},1000); mo.disconnect();
   var bad=[];
   if(n>2)bad.push('捲到 200 之後 1 秒內縮放切換了 '+n+' 次');
   if(!document.body.classList.contains('scrolled'))bad.push('捲到 200 沒有切成已捲動');
   var h1=document.documentElement.scrollHeight;
   if(Math.abs(h1-h0)>1)bad.push('捲下去頁面高度從 '+h0+' 變成 '+h1);
   pad.remove(); window.scrollTo(0,0); document.body.classList.remove('scrolled'); await T.idle();
   return bad.join('；');
 """),
]
CHECKS=CHECKS+SCROLL_CHECKS

# 職缺名稱、彈藥、備註是 agent 從職缺頁讀來的:網頁裡夾的 HTML 不能在看板上變成真的元素、跑起來
def xss_job(board):
    import board_doc as bd
    evil = 'https://jobs.example.test/xss-probe'
    def mut(data, _fb):
        data['jobs'] = [j for j in data['jobs'] if j.get('id') != evil] + [{
            'id': evil, 'target': '<img src=x onerror="window.__xss=1">危險職缺 · Probe Co',
            'ammo': '<img src=x onerror="window.__xss=2">', 'note': '[點我](javascript:window.__xss=3) <b onmouseover=x>粗</b>',
            'chan': '官方', 'bk': False, 'dead': False, 'added': __import__('datetime').date.today().isoformat(),
            'posted_at': __import__('datetime').date.today().isoformat(), 'posted_src': '" onmouseover="window.__xss=4" x="',
            'src': {'mode': 'deeper', 'fit': '<img src=x onerror="window.__xss=5">'}, 'sum': {'fit': '檢查用'}}]
    bd.set_data(mut, live=board)
    return {'fid': evil}

XSS_CHECKS: list[tuple] = [
 ('職缺頁讀來的字不會在看板上變成程式(名稱、彈藥、備註、刊登來源、對味分數裡的 HTML 照字顯示)',"""
   await T.resync();
   document.querySelector('[data-tab="none"]').click(); await T.idle();
   var hs=document.querySelectorAll('#app .cohead'), c=null;
   for(var i=0;i<hs.length&&!c;i++){if(!hs[i].parentNode.open){hs[i].click(); await T.frame();} c=T.card(P.fid);}
   var bad=[];
   if(!c)return '找不到那張測試卡';
   if(window.__xss)bad.push('卡上的 HTML 被執行了(__xss='+window.__xss+')');
   if(c.querySelector('[onerror],[onmouseover]'))bad.push('卡上出現職缺頁夾帶的 HTML 元素');
   if(c.querySelector('a[href^="javascript"]'))bad.push('備註裡的 javascript: 連結變成可以點');
   if(c.textContent.indexOf('<img')<0)bad.push('職缺名稱裡的字沒有照原樣顯示');
   document.querySelector('[data-tab="none"]').click();
   return bad.join('；');
 """, 'xss_job'),
]
CHECKS=CHECKS+XSS_CHECKS
CHECKS=CHECKS+VERIFY_CHECKS

# 跑準備區:副本上跑的是 job_fake(照真的格式寫進度、最後把準備區的卡推到待你決定),
# 不會派 agent。放最後:它會把副本上整個準備區清空。
PREP_CHECKS: list[tuple] = [
 ('跑準備區:按了看得到在跑,跑完卡片自己到「待你決定」、告訴他,不用重整',"""
   document.querySelector('[data-tab="prep"]').click();
   var b=document.querySelector('#prepbar [data-prep]'); if(!b)return '準備區最上面沒有按鈕';
   var fb=FB0(), ids=Object.keys(fb).filter(function(k){return fb[k]&&fb[k].app==='prep'&&!fb[k].rm;});
   if(!ids.length){document.querySelector('[data-tab="none"]').click(); return '準備區沒有卡可以跑';}
   b.click(); await T.until(function(){return /正在跑|準備開跑|跑準備區中/.test(document.getElementById('prepbar').textContent);});
   var bad=[];
   if(!/正在跑|準備開跑|跑準備區中/.test(document.getElementById('prepbar').textContent))bad.push('按了看不出在跑');
   if(!document.querySelector('[data-tab="prep"] .ivn'))bad.push('分頁上看不出在跑');
   var b2=document.querySelector('#prepbar [data-prep]'); if(b2&&!b2.disabled)bad.push('跑的時候還按得下去(按兩下會把跑到一半的砍掉)');
   await T.until(function(){return /上一輪/.test((document.getElementById('prepbar')||{}).textContent||'');},40000);
   await T.idle();
   var fb2=FB0(), moved=ids.filter(function(k){return (fb2[k]||{}).app==='ready';}).length;
   if(moved!==ids.length)bad.push('跑完頁面上只有 '+moved+'/'+ids.length+' 張到待你決定(要重整才看得到)');
   // 跑完的通知跟著下一次跟後台對時才出來(頁上先寫「上一輪」):等它出來,不是看當下那一刻
   if(!await T.until(function(){return /履歷準備好了/.test(T.snack());},8000))bad.push('跑完沒告訴他');
   document.querySelector('[data-tab="none"]').click();
   return bad.join('；');
 """),
]

def status_issue(board):
    """模擬投遞前驗收重跑之後多了一個問題(board_status --write 也是走看板檔唯一的寫入)。"""
    import board_doc as bd
    import board_status
    def put(d):
        fb=d['fb']
        ready=[j['id'] for j in d['data']['jobs'] if (fb.get(j['id']) or {}).get('app')=='ready']
        fid=ready[0] if ready else None
        if not fid: return bd.SKIP
        st=dict(d['data'].get('status') or {},schema_version=board_status.SCHEMA_VERSION)
        st['issues']=[x for x in st.get('issues') or [] if x.get('jid') not in ready]+[
            {'jid':fid,'t':'','stage':'ready','kind':'files','msg':'測試用的原因'}]
        d['data']['status']=st
        return {'fid':fid}
    got=bd.rewrite(put,board,by='board_check')
    return {} if got is bd.SKIP else got

# 找新職缺:副本上跑的是 job_fake(照真的格式寫進度、在副本加兩筆假職缺),不會派 agent。
FIND_CHECKS: list[tuple] = [
 ('找新職缺:貼網址加入,沒加成卡的(頁面上看不到職缺)列在貼網址那一格底下、點得開,不進回報區',"""
   // 2026-10-12:沒加成卡的被塞進回報區,一整段網址、截在半路,點開只有一顆沒意義的「處理好了」
   var d=document.getElementById('finddet'); if(!d)return '頁首沒有找新職缺';
   d.open=true; await T.idle();
   var inbox0=((await T.state())['__inbox__']||[]).filter(function(x){return !x.done;}).length;
   var miss='https://listing.example.test/nojob/backend-engineer';
   T.type(document.getElementById('add-urls'),'https://jobs.example.test/paste-1\\nhttps://jobs.example.test/paste-2\\n'+miss);
   T.press('[data-addurls]');
   var res=await T.until(function(){return document.querySelector('.add-res');},20000);
   if(!res)return '加完之後,貼網址那一格底下沒有這一輪的結果';
   var bad=[], txt=res.textContent;
   if(!/貼的 3 個網址,有 1 個沒有加進新職缺/.test(txt)||!/找不到那個職缺/.test(txt))bad.push('沒講清楚幾個沒加、為什麼:'+txt.slice(0,80));
   var list=res.querySelector('details'); if(list)list.open=true; await T.frame();
   var a=res.querySelector('a[href="'+miss+'"]');
   if(!a)bad.push('沒加成卡的那一張沒有列出來、點不開');
   else if(!/職缺列表/.test(a.closest('li').textContent))bad.push('沒講為什麼沒加');
   var inbox1=((await T.state())['__inbox__']||[]).filter(function(x){return !x.done;}).length;
   if(inbox1!==inbox0)bad.push('回報區多了 '+(inbox1-inbox0)+' 則(他沒有要處理的,不該進回報區)');
   return bad.join('；');
 """),
 ('找新職缺:打一句方向按下去,看得到在找,找完新缺自己出現在待評估、告訴他,不用重整',"""
   var d=document.getElementById('finddet'); if(!d)return '頁首沒有找新職缺';
   d.open=true; await T.idle();          // 預設收起來,要先展開才按得到
   var n0=JSON.parse(document.getElementById('data-jobs').textContent).jobs.length;
   var tab=document.querySelector('[data-tab="none"]'), c0=+(tab.querySelector('.n')||{}).textContent||0;
   var ta=document.getElementById('find-dir'); T.type(ta,'測試方向');
   var findNotice='';
   var noticeObserver=new MutationObserver(function(){
     var el=document.getElementById('snack');
     if(el&&el.classList.contains('on')&&/找缺完成/.test(el.textContent))findNotice=el.textContent;
   });
   noticeObserver.observe(document.body,{attributes:true,childList:true,characterData:true,subtree:true});
   document.querySelector('#findrow [data-find="dir"]').click();
   var stage=await T.until(function(){
     var st=document.getElementById('find-st').textContent;
     if(/找缺完成/.test(T.snack()))findNotice=T.snack();
     if(/正在找/.test(st))return {running:true,text:st};
     var count=+(document.querySelector('[data-tab="none"] .n')||{}).textContent||0;
     if(/上一輪/.test(st)&&count===c0+2)return {running:false,text:st,count:count};
     return false;
   },20000);
   var bad=[];
   if(!stage)bad.push('按下後,期限內沒有看到找缺進度或完成結果');
   else if(stage.text.indexOf('測試方向')<0)bad.push('看不出是照哪個方向在找');
   var active=document.getElementById('find-st').textContent;
   if(stage&&/正在找/.test(active)){
     var b=document.querySelector('#findrow [data-find="deep"]'); if(b&&!b.disabled)bad.push('找的時候還按得下去');
   }
   var result=await T.until(function(){
     var st=document.getElementById('find-st').textContent, snack=T.snack();
     if(/找缺完成/.test(snack))findNotice=snack;
     var count=+(document.querySelector('[data-tab="none"] .n')||{}).textContent||0;
     return /上一輪/.test(st)&&count===c0+2&&findNotice ? {text:st,count:count} : false;
   },20000);
   noticeObserver.disconnect();
   if(!result)result={text:document.getElementById('find-st').textContent,
     count:+(document.querySelector('[data-tab="none"] .n')||{}).textContent||0};
   if(!/上一輪/.test(result.text))bad.push('找缺結果沒有在期限內出現('+result.text+')');
   var c1=result.count;
   if(c1!==c0+2)bad.push('待評估從 '+c0+' 變成 '+c1+'(應該多 2 筆,頁面沒跟上)');
   if(!/找缺完成/.test(findNotice||T.snack()))bad.push('找完沒告訴他(狀態:'+result.text+';目前提示:'+T.snack()+')');
   return bad.join('；');
 """),
]

FIND_CHECKS.append(
 ('找新職缺:「__ 分鐘」格子預設 15、清空是不限時、改了存進設定,按找缺這輪帶著那個分鐘數,跑完講找到/丟掉/進看板',"""
   var bad=[], d=document.getElementById('finddet'); if(!d)return '頁首沒有找新職缺';
   d.open=true; await T.idle();
   if(document.querySelector('#findrow [data-firstfind]'))bad.push('按過喜歡了還在提醒他先寫方向');
   var fm=document.querySelector('#findrow input[data-findmin]'); if(!fm)return '找缺那一列沒有「__ 分鐘」格子';
   if(fm.value!=='15')bad.push('新使用者預設應該是 15 分鐘,格子是「'+fm.value+'」');
   if(fm.placeholder!=='不限時')bad.push('格子空著的淡字應該是「不限時」,是「'+fm.placeholder+'」');
   // 跑完一輪找缺那一列會重畫:每次都重新找格子,不拿舊的
   function q(){return document.querySelector('#findrow input[data-findmin]');}
   async function setMin(v){fm=q(); fm.value=v; fm.dispatchEvent(new Event('change',{bubbles:true})); await T.idle();
     var st=await fetch('/api/settings').then(function(r){return r.json();});
     return (st.effective.search||{}).find_minutes;}
   var got=await setMin('');
   if(got!==0)bad.push('清空之後設定應該存成 0(不限時),是 '+JSON.stringify(got));
   got=await setMin('20');
   if(got!==20)bad.push('改成 20 之後設定是 '+JSON.stringify(got));
   var before=T.snack(); got=await setMin('-3');
   if(got!==20)bad.push('填了 -3 不該存,設定變成 '+JSON.stringify(got));
   if(!/1~999/.test(T.snack()))bad.push('填了 -3 沒講要寫 1~999(提示:'+T.snack()+')');
   // 前一條檢查已經跑過一輪:畫面上本來就寫著「上一輪…」。記下那一輪的結束時間,等到新的一輪結束才算
   var rev=function(){return fetch('/api/rev').then(function(r){return r.json();});};
   var prev=((await rev()).research||{}).finished_at||0, rv=null;
   document.querySelector('#findrow [data-find="deep"]').click();
   await T.until(async function(){var x=await rev(), r0=x.research||{};
     if(r0.phase==='done'&&(r0.finished_at||0)>prev)rv=x; return rv;},20000);
   if(!rv){bad.push('找缺沒有在期限內跑完'); rv=await rev();}
   await T.until(function(){return /上一輪/.test(document.getElementById('find-st').textContent);},8000);
   var result=document.getElementById('find-st').textContent;
   // 副本上的假找缺跑得很快,「正在找… / 最多找 N 分鐘」那一下常常看不到;直接看這輪的進度帶了幾分鐘
   if((rv.research||{}).minutes!==20)bad.push('這輪沒有帶著格子的 20 分鐘出發(進度裡是 '+JSON.stringify((rv.research||{}).minutes)+')');
   else if(!/找到 3 張、丟掉 1 張\\(照你的設定 1、agent 說的 0\\)、進看板 2 張/.test(result))bad.push('跑完沒照實講三個數字,或說法跟下面清單不同:'+result);
   if(!/跑了(不到 )?\\d+ 分鐘\\(上限 20 分鐘\\)/.test(result))bad.push('跑完沒寫這輪跑了多久、上限多少:'+result);
   var why=await T.until(function(){return document.querySelector('#find-st .find-why');},8000);
   if(!why||!/沙箱:交件少的原因/.test(why.textContent))bad.push('沒列出這輪 agent 寫的交件說明');
   // 填完馬上按(不等存設定):這輪也要帶著剛填的值
   prev=((await rev()).research||{}).finished_at||0; rv=null;
   fm=q(); fm.value='7'; fm.dispatchEvent(new Event('change',{bubbles:true}));
   document.querySelector('#findrow [data-find="deep"]').click();
   await T.until(async function(){var y=await rev(), r1=y.research||{};
     if(r1.phase==='done'&&(r1.finished_at||0)>prev)rv=y; return rv;},20000);
   if(!rv||(rv.research||{}).minutes!==7)bad.push('填完馬上按,這輪沒帶著剛填的 7 分鐘(進度裡是 '+JSON.stringify(rv&&(rv.research||{}).minutes)+')');
   // 上限只管在找的那一段:之後逐張判斷(帶 step)不拿它當分母,不然看起來超時又停不下來(#767)
   var of=window.fetch, step='';
   window.fetch=function(u){var p=of.apply(this,arguments); if(String(u).indexOf('/api/rev')!==0)return p;
     return p.then(function(r){return r.json();}).then(function(v){
       v.research={running:true,phase:'agent',step:step,mode:'deep',minutes:15,t0:Date.now()/1000-43*60};
       return new Response(JSON.stringify(v),{status:200,headers:{'Content-Type':'application/json'}});});};
   try{
     var shown=function(want){return T.until(function(){var t=document.getElementById('find-st').textContent; return want.test(t)&&t;},9000);};
     var t1=await shown(/agent 在找.*已 43 分鐘/i); if(!/最多找 15 分鐘/.test(t1||''))bad.push('在找的時候沒寫最多找幾分鐘:'+t1);
     step='核對職缺頁'; var t2=await shown(/核對職缺頁.*已 43 分鐘/); if(!t2||/最多找/.test(t2))bad.push('逐張判斷時還拿找的上限當分母:'+t2);
   }finally{window.fetch=of;}
   await setMin('15');
   return bad.join('；');
 """))

FIND_CHECKS.append(
 ('找新職缺:每輪丟掉的職缺逐張列在「最近幾輪」,寫明誰丟的、哪一條、核對過的值,丟錯的按一下加進看板',"""
   // #808:以前只有「清掉幾張」的數字,丟掉的是哪幾張、為什麼看不到,他沒辦法檢查 agent 有沒有讀錯丟錯
   var d=document.getElementById('finddet'); if(!d)return '頁首沒有找新職缺';
   d.open=true; await T.idle();
   var rev=function(){return fetch('/api/rev').then(function(r){return r.json();});};
   var prev=((await rev()).research||{}).finished_at||0;
   document.querySelector('#findrow [data-find="wide"]').click();
   if(!await T.until(async function(){var r=(await rev()).research||{}; return r.phase==='done'&&(r.finished_at||0)>prev;},20000))
     return '找缺沒有在期限內跑完';
   await T.until(function(){return document.querySelector('#find-rounds .gone-fold');},8000);
   var more=document.querySelector('#findrow details[data-fold="findmore"]'); if(!more)return '沒有「找過幾輪」那一塊';
   more.open=true; await T.idle();
   var g=document.querySelector('#find-rounds .gone-fold'); if(!g)return '「最近幾輪」沒有列出丟掉的職缺(副本上的假找缺每輪丟一張)';
   var bad=[];
   if(!/丟掉的 1 張/.test(g.querySelector('summary').textContent))bad.push('沒寫丟掉幾張:'+g.querySelector('summary').textContent);
   g.open=true; await T.idle();
   var item=g.querySelector('.gone'); if(!item)return bad.concat('展開後沒有逐張列出').join('；');
   var t=item.textContent;
   if(!/沙箱假職缺 3/.test(t))bad.push('沒寫是哪一張職缺');
   if(!/程式/.test(item.querySelector('.gone-tag').textContent)||!/不符你設的條件:應徵人數/.test(t))bad.push('沒寫是程式照哪一條丟的:'+t.slice(0,80));
   if(!/300 人應徵/.test(t))bad.push('沒列程式核對過的應徵人數');
   if(!/沒有截圖/.test(t))bad.push('沒有截圖的那張沒照實寫');
   var a=item.querySelector('a.gone-t'); if(!a||!/example\\.test\\/fake/.test(a.href))bad.push('職缺名稱點不開原頁');
   if(!item.querySelector('[data-goneadd]'))bad.push('丟錯的沒有「加進看板」');
   // agent 判過不送的:「最近幾輪」只留五輪,另外一塊一直列著(之後找到也不再讀)
   var tf=document.querySelector('#findrow details[data-fold="findturned"]');
   if(!tf)bad.push('沒有「agent 判過不送的職缺」那一塊');
   else{tf.open=true;
     var row=await T.until(function(){var r=document.querySelector('#find-turned .gone'); return r&&/沙箱假職缺 4/.test(r.textContent)&&r;},8000);
     if(!row)bad.push('agent 判過不送的那張沒有列出來');
     else if(!/agent 說不投/.test(row.textContent)||!/沙箱:跟你要的方向無關/.test(row.textContent))bad.push('判過不送的沒寫 agent 怎麼說:'+row.textContent.slice(0,80));}
   return bad.join('；');
 """))

FIND_CHECKS.append(
 ('找新職缺:第一次用時提醒先寫一句方向;這輪全部丟掉時,不用重新整理就列出丟掉的職缺',"""
   // Sol 審 #812:輪詢拿到空的職缺清單就整包略過,這輪的丟掉紀錄要重新整理才看得到;第一次用的人正是空看板
   var d=document.getElementById('finddet'); if(!d)return '頁首沒有找新職缺';
   d.open=true; await T.idle();
   var hint=document.querySelector('#findrow [data-firstfind]');
   if(!hint||!hint.offsetHeight||!/照這個方向找/.test(hint.textContent))return '還沒表態過,沒提醒他先寫一句方向再找比較準';
   var rev=function(){return fetch('/api/rev').then(function(r){return r.json();});};
   var prev=((await rev()).research||{}).finished_at||0;
   T.type(document.getElementById('find-dir'),'沙箱:全部丟掉');
   document.querySelector('#findrow [data-find="dir"]').click();
   if(!await T.until(async function(){var r=(await rev()).research||{}; return r.phase==='done'&&(r.finished_at||0)>prev;},20000))
     return '找缺沒有在期限內跑完';
   var more=document.querySelector('#findrow details[data-fold="findmore"]'); if(!more)return '沒有「找過幾輪」那一塊';
   more.open=true;
   var g=await T.until(function(){var x=document.querySelector('#find-rounds .gone-fold'); return x&&/丟掉的 1 張/.test(x.textContent)&&x;},8000);
   return g?'':'這輪丟掉的職缺沒有列出來(要重新整理才看得到)';
 """, 'empty_board', {'fresh_page': True}))
FIND_CHECKS.append(('找新職缺:職缺放回看板', "return '';", 'refill_board', {'fresh_page': True, 'with_previous': True}))

FIND_CHECKS.append(
 ('每顆派 agent 的按鈕旁邊都有「📝 prompt」,點開是彈窗、不是把版面撐開',"""
   var bad=[];
   var fd2=document.getElementById('finddet'); if(fd2)fd2.open=true; await T.idle();
   var b=document.querySelector('#findrow [data-pvopen="find"]');
   if(!b)return '找新職缺那條沒有 📝 prompt';
   b.click(); await T.until(function(){var p=document.getElementById('pv-pre'); return p&&p.textContent.length>=200;});
   var ov=document.getElementById('rzmodal');
   if(!ov||ov.style.display==='none')bad.push('點了沒開彈窗');
   // 直接看 prompt 在哪:要在蓋在上面(position:fixed)的彈窗裡,不能塞進頁面。
   // 以前量整頁高度前後比,背景剛好有別的東西重畫(前一條觸發的找缺跑完)就誤判,偶發失敗(#210)
   var pv=document.getElementById('pv-pre');
   if(pv&&(!pv.closest('#rzmodal')||getComputedStyle(ov).position!=='fixed'||pv.closest('#app')))bad.push('把版面撐開了(應該蓋在上面)');
   var pre=document.getElementById('pv-pre');
   if(!pre||pre.textContent.length<200)bad.push('彈窗裡看不到 prompt 內容');
   else if(pre.textContent.indexOf('抓網頁鐵律')<0)bad.push('顯示的不是真的會送出去的那份');
   var tabs=ov?ov.querySelectorAll('[data-pvtab]').length:0;
   if(tabs<4)bad.push('找缺的四份(更深/更廣/方向/判斷)沒有都在('+tabs+')');
   var t2=ov&&ov.querySelector('[data-pvtab="judge"]');
   if(t2){t2.click(); await T.idle();
     var p2=document.getElementById('pv-pre');
     if(!p2||p2.textContent.length<200)bad.push('切到「逐張判斷」看不到內容');
     // 「這份不是最終樣子」要在最上面看得到,不能是灰字埋在最底下(他因此誤會過)
     var n=document.getElementById('pv-note');
     if(!n||n.style.display==='none'||!n.textContent.trim())bad.push('骨架那份沒講清楚後面還會接東西');
     else if(p2&&n.compareDocumentPosition(p2)!==Node.DOCUMENT_POSITION_FOLLOWING)bad.push('說明沒放在 prompt 上面');}
   var x=ov&&ov.querySelector('.rzm-x'); if(x)x.click(); else bad.push('沒有關掉的按鈕');
   await T.idle();
   if(ov&&ov.style.display!=='none')bad.push('關不掉');
   return bad.join('；');
 """))


SAVE_CHECKS.append(
 ('篩選那一排:只有兩種形狀,而且每一顆按下去都真的有反應',"""
   // 同一個病根踩過好幾次:控制項畫在 #app 裡,處理它的監聽器卻掛在別的容器上,
   // 按了不會報錯、就是沒反應。這條把「按了有沒有事發生」變成會失敗的檢查。
   document.querySelector('[data-tab="all"]').click(); await T.idle();
   // 動作那一種(「已封鎖 N 家」)封鎖了才會出現:先封鎖一家,驗完解除
   T.press('#app .corow>.more>.more-b'); await T.idle();
   var co=T.press('#app .more-m:not([hidden]) [data-block]').getAttribute('data-block'); await T.idle();
   var bar=document.querySelector('.ctlbar'); if(!bar)return '找不到那一排控制項';
   var bad=[], kinds={};
   [].slice.call(bar.children).forEach(function(c){kinds[c.className]=1;});
   var ks=Object.keys(kinds).sort();
   if(ks.join(',')!=='ctl,ctl-act')
     bad.push('這一排該剛好是篩選、動作兩種形狀,實際是:'+ks.join('、'));
   // 每一顆篩選:點開必須有選單
   T.press('[data-ctl]',bar); await T.idle();
   if(!document.getElementById('ctlmenu'))bad.push('篩選點了沒展開');
   T.press('[data-ctl]',bar); await T.idle();
   // 動作那顆:按下去畫面一定要變(打開封鎖名單)
   T.press('[data-blocklist]',bar); await T.idle();
   var ub=document.querySelector('#rzmodal [data-unblock="'+CSS.escape(co)+'"]');
   if(!ub)bad.push('「已封鎖」按了沒反應(封鎖名單沒打開)');
   else{ub.click(); await T.idle();}
   var x=document.querySelector('#rzmodal .rzm-x'); if(x)x.click(); await T.idle();
   return bad.join('；');
 """))

SAVE_CHECKS.append(
 ('找新職缺面板裡每一顆都真的有反應(不是按了沒事)',"""
   // 這幾顆長在 #findbar,處理器如果掛在 #app 上,按了完全沒反應;
   // 開關又用 delete 關掉,而存檔只送還存在的 key,所以永遠存不回去。兩種都看不出錯誤。
   var d=document.getElementById('finddet'); if(!d)return '頁首沒有找新職缺';
   d.open=true; await T.idle();
   var bad=[];
   var sw=d.querySelector('[data-afree]'); if(!sw)return '沒有 agent 數量的開關';
   var a0=(await T.state())['__agentfree__'];
   sw.click(); await T.idle();
   var a1=(await T.state())['__agentfree__'];
   if(String(a0||0)===String(a1||0))bad.push('agent 開關按了存不進去('+a0+'→'+a1+')');
   sw.click(); await T.idle();
   // 指名要找的:加一個、再刪掉,兩邊都要真的動到
   var h=T.press('#app .cohead'); await T.idle();
   T.press('[data-coseed]',h.closest('.corow')); await T.idle();
   var n1=((await T.state())['__seeds__']||[]).length;
   if(!n1)bad.push('「找這家更多」按了沒加進清單');
   var d2=document.getElementById('finddet');   // 加完會整頁重畫,原本那個節點已經被換掉
   if(d2){d2.open=true;} await T.idle();
   var del=document.querySelector('#findrow [data-seeddel]');
   if(!del)bad.push('清單上沒有拿掉的按鈕(加進去之後那一條沒有重畫?)');
   else{del.click(); await T.idle();
     if((((await T.state())['__seeds__'])||[]).length>=n1)bad.push('指名要找的刪不掉');}
   h.click();
   return bad.join('；');
 """))

SAVE_CHECKS.append(
 ('「待你決定」一鍵全變可投遞:只推通過驗收的,沒過的一張都不准動,可以復原',"""
   document.querySelector('[data-tab="ready"]').click(); await T.idle();
   var bar=document.getElementById('readybar'); if(!bar)return '「待你決定」沒有那條 bar';
   var b=bar.querySelector('[data-readyall]'); if(!b)return '沒有「全部變成可投遞」';
   var st0=await T.state(), bad=[];
   var ready0=Object.keys(st0).filter(function(k){return st0[k]&&st0[k].app==='ready';});
   if(b.disabled)return '示範看板上沒有過關、可以推進的卡(這條驗不到)';
   b.click(); await T.idle();
   var st1=await T.state();
   var moved=ready0.filter(function(k){return st1[k]&&st1[k].app==='ship';});
   if(!moved.length)bad.push('按了一張都沒動');
   // 沒過驗收的不准被推走
   var iss={}, D0=JSON.parse(document.getElementById('data-jobs').textContent);
   ((D0.status||{}).issues||[]).forEach(function(x){iss[x.jid]=1;});
   moved.forEach(function(k){if(iss[k])bad.push('把沒過驗收的推進可投遞了');});
   var u=document.querySelector('#snack .snack-undo'); if(!u)return (bad.join('；')||'')+'；沒有復原';
   u.click(); await T.idle();
   var st2=await T.state();
   moved.forEach(function(k){if(!st2[k]||st2[k].app!=='ready')bad.push('復原後沒回到「待你決定」');});
   await T.idle();   // 這條動了很多張卡:存檔落地才交給下一條檢查
   return bad.join('；');
 """))

SAVE_CHECKS.append(
 ('封鎖一家之後,「🚫 已封鎖」點開的封鎖名單看得到那幾張缺,解得開,真的清掉是另一顆按鈕',"""
   document.querySelector('[data-tab="all"]').click(); await T.idle();
   T.open(0); await T.idle();
   var grp0=document.querySelector('#app details.cogrp[open]'); if(!grp0)return '沒有展開的公司';
   var mb0=grp0.closest('.corow').querySelector('[data-omore]'); if(!mb0)return '公司列沒有 ⋯';
   mb0.click(); await T.idle();
   var b=grp0.closest('.corow').querySelector('.more-m [data-block]'); if(!b)return '⋯ 裡看不到封鎖';
   var co=b.getAttribute('data-block');
   b.click(); await T.idle();
   // 封鎖名單在篩選列「🚫 已封鎖 N 家」點開的小視窗裡(已移除那一頁只放移除的卡片)
   var chip=document.querySelector('[data-blocklist]'); if(!chip)return '封鎖之後篩選列沒有「🚫 已封鎖」';
   chip.click(); await T.idle();
   var bad=[];
   // 他板上本來就可能有封鎖過的公司,要找的是「剛剛封鎖的那一家」那一組,不是第一組
   var grp=[].slice.call(document.querySelectorAll('#rzmodal .blkgrp')).filter(function(g){
     return (g.querySelector('.coname')||{}).textContent===co;})[0];
   if(!grp){var ub0=document.querySelector('#rzmodal [data-unblock="'+co+'"]'); if(ub0)ub0.click(); else if(typeof toggleBlock==='function')toggleBlock(co);
     return '封鎖名單看不到剛封鎖的那家('+co+')';}
   grp.open=true; await T.idle();
   if(!grp.querySelector('[data-unblock]'))bad.push('沒有解除封鎖的按鈕');
   if(!grp.querySelector('[data-blockdel]'))bad.push('沒有另一顆「真的清掉」');
   if(!grp.querySelector('article'))bad.push('點開看不到這家是哪幾張缺(等於憑空消失)');
   var ub=grp.querySelector('[data-unblock]'); if(ub){ub.click(); await T.idle();}
   var st=await T.state();
   if((st['__block__']||[]).indexOf(co)>=0)bad.push('解除封鎖沒存進去');
   var x=document.querySelector('#rzmodal .rzm-x'); if(x)x.click();
   return bad.join('；');
 """))

SAVE_CHECKS.append(
 ('公司列「全部進準備區」:一次丟進去、存得住,已經在管線裡的不動,可以復原',"""
   document.querySelector('[data-tab="all"]').click(); await T.idle();
   T.open(0); await T.idle();
   var head=document.querySelector('#app summary.cohead'); if(!head)return '找不到公司列';
   var bad0=[];
   // 公司層級的動作一律在 ⋯ 裡:誤點 ⋯ 只是開選單,代價是零;攤在外面誤點就整家不見了
   var mb=head.closest('.corow').querySelector(':scope>.more [data-omore]'); if(!mb)return '公司列沒有 ⋯';
   [].slice.call(head.querySelectorAll('button')).concat([].slice.call(head.closest('.corow').querySelectorAll(':scope>.more button'))).forEach(function(x){
     if(!x.hasAttribute('data-omore')&&!x.closest('.more-m'))
       bad0.push('公司列上又出現攤在外面的動作:'+x.textContent.trim());});
   mb.click(); await T.idle();
   var b=head.closest('.corow').querySelector('.more-m [data-coprep]');
   if(!b)return (bad0.join('；')||'')+'；⋯ 裡看不到「全部進準備區」';
   var st0=await T.state();
   var before=Object.keys(st0).filter(function(k){return st0[k]&&st0[k].app;}).length;
   b.click(); await T.idle();
   var st1=await T.state(), bad=[];
   var after=Object.keys(st1).filter(function(k){return st1[k]&&st1[k].app==='prep';}).length;
   if(after<=0)bad.push('按了沒有任何一張進準備區');
   // 已經在管線裡的不准被拉回來
   Object.keys(st0).forEach(function(k){
     var a=st0[k]&&st0[k].app;
     if(a&&a!=='prep'&&st1[k]&&st1[k].app==='prep')bad.push('把已經在「'+a+'」的卡拉回準備區了');});
   var u=document.querySelector('#snack .snack-undo'); if(!u)return (bad.join('；')||'')+'；沒有復原';
   u.click(); await T.idle();
   var st2=await T.state();
   var back=Object.keys(st2).filter(function(k){return st2[k]&&st2[k].app;}).length;
   if(back!==before)bad.push('復原之後沒回到原樣('+before+' → '+back+')');
   return bad.join('；');
 """))


def research_round(board):
    """為看板的找缺歷史面板放一筆測試資料。"""
    import board_doc as bd
    bd.set_data(lambda data, fb: data.__setitem__('research', [{'round': '2026-09-22 04:30', 'mode': 'dir',
        'direction': '測試方向二', 'judged': 3, 'kept': 0, 'added': [], 'dropped': {}, 'notes': '往 X 找'}]), live=board)
    return {}

CHECK_RESUME = 'board-check'   # 副本唯一那份履歷的 id:要寫客製紀錄的檢查照它寫,才是卡上真的會寄的那份
CHECK_CUSTOM = 'custom/board-check-review.txt'   # 等你看的那份客製版(看差異用)


def seed_check_resume(url):
    """Sandbox 的找缺檢查先放一份假的可讀履歷,不碰真實資料夾。"""
    setup_timeout = 60
    with urllib.request.urlopen(url + '/api/settings', timeout=setup_timeout) as response:
        settings = json.load(response)['settings']
    resume = settings.setdefault('resume', {})
    langs = resume.get('langs') or ['zh']
    lang = 'zh' if 'zh' in langs else langs[0]
    rel = 'resume/board-check.txt'
    upload = urllib.request.Request(url + '/api/file?path=' + rel,
                                    data='示範履歷：供看板找缺規矩檢查。'.encode('utf-8'),
                                    method='PUT', headers={'Origin': url, 'User-Agent': 'board-check'})
    with urllib.request.urlopen(upload, timeout=setup_timeout) as response:
        if response.status != 200:
            raise RuntimeError('無法建立看板檢查用履歷')
    resume['resumes'] = [{'id': CHECK_RESUME, 'name': '看板檢查履歷', 'enabled': True,
                         'files': {lang: rel}}]
    resume['attachments'] = []
    body = json.dumps({'settings': settings}, ensure_ascii=False).encode('utf-8')
    save = urllib.request.Request(url + '/api/settings', data=body, method='POST',
                                  headers={'Origin': url, 'Content-Type': 'application/json'})
    with urllib.request.urlopen(save, timeout=setup_timeout) as response:
        if response.status != 200:
            raise RuntimeError('無法儲存看板檢查用履歷設定')


def seed_sync_review(_board=None):
    """給設定頁的同步清單檢查一份多分頁假資料;只在那一條種,每串檢查開始時清回去(見 restore_profiles)。"""
    visual = {
        'evidence': 'board-check-sync-list', 'item': '履歷摘要',
        'intended_changes': [
            {'item': '履歷摘要', 'before': '原本的摘要', 'after': '新版摘要',
             'marker': '原稿一字不差找到'},
            {'item': '舊技能', 'before': '待移除技能', 'after': '', 'marker': '',
             'before_read': True, 'after_read': False},
        ],
        'pages_compared': [
            {'page_tab_id': 'one', 'page_url': 'https://sync.example/profile/one'},
            {'page_tab_id': 'two', 'page_url': 'https://sync.example/profile/two'},
        ],
        'page_changes': [{
            'page_tab_id': 'one', 'page_url': 'https://sync.example/profile/one',
            'item': '摘要', 'before_text': '原本的摘要', 'after_text': '新版摘要',
            'before_shot': 'before.png', 'after_shot': 'after.png', 'verdicts': ['文字改動'],
        }],
    }
    unchanged = {
        'evidence': 'board-check-sync-list', 'item': '沒有變動的頁',
        'before_text': '沒有變動的頁面內容', 'after_text': '沒有變動的頁面內容',
        'pages_compared': [{'page_tab_id': 'three', 'page_url': 'https://sync.example/profile/three'}],
        'page_changes': [],
    }
    entry = {'read': 'https://sync.example/profile/one', 'edit': 'https://sync.example/profile/one',
             'sync_version': 'board-check-sync-list', 'sync_visuals': [visual, unchanged]}
    path = os.path.join(os.environ['JOBSALVO_HOME'], 'profiles.json')
    with open(path, 'w', encoding='utf-8') as file:
        json.dump({'board-check.example': {'zh/' + CHECK_RESUME: entry}}, file, ensure_ascii=False)


def restore_profiles(pristine):
    """平台履歷登記回到開跑時的樣子:某一條種的平台履歷不帶到下一串(步數量測要量的是示範看板本身)。"""
    path = os.path.join(os.environ['JOBSALVO_HOME'], 'profiles.json')
    if pristine is None:
        if os.path.exists(path):
            os.remove(path)
    else:
        with open(path, 'wb') as file:
            file.write(pristine)


def flow_off(home):
    """這些規矩驗的是他手動按的那條路(種資料、按按鈕、看結果)。自動流程開著的話,
    種下去的新卡會被它接走(自動準備、自動填表),驗不到手動那條。所以副本預設關著,
    自動流程那幾條自己開、驗完自己關(見 shot.flow)。"""
    path = os.path.join(home, 'jobsalvo.json')
    data = {}
    if os.path.isfile(path):
        with open(path, encoding='utf-8') as f:
            data = json.load(f)
    data['flow'] = dict(shot.FLOW_OFF)
    with open(path, 'w', encoding='utf-8') as f:
        json.dump(data, f, ensure_ascii=False, indent=2)


def sandbox(path, body=None, method=None, headers=None, timeout=10, raw=False):
    """打這一輪開的副本看板的 API(shot.sandbox_api,先驗是本機)。"""
    return shot.sandbox_api(shot.SB_URL[0], path, body, method, headers, timeout, raw)


def preference_note(home):
    """設定頁的 browser check 用假的偏好筆記,只寫在本輪臨時 home。"""
    path = os.path.join(home, 'preference-note.md')
    os.makedirs(home, exist_ok=True)
    with open(path, 'w', encoding='utf-8') as f:
        f.write('# 偏好筆記\n\n## 使用者自訂\n\n使用者自訂原話\n\n'
                 '## Agent 假設\n\n- Agent 假設原文｜出處：卡片甲；支持 1；反例 0\n')
    return {}


def check_bank_export_and_history():
    """Exercise the real save route against disposable data and verify both Git states."""
    import copy
    import time
    import threading
    from http.server import ThreadingHTTPServer
    from unittest import mock
    import board_doc as bd
    import board_server as server_app
    import config as cf
    import folder_history
    import settings_api
    previous_cf_home = cf.HOME
    with tempfile.TemporaryDirectory(prefix='boardcheck-history-') as home:
        previous_home = os.environ.get('JOBSALVO_HOME')
        previous_state = server_app.STATE
        cf.reload(home)
        settings = copy.deepcopy(cf.DEFAULTS)
        settings['board']['file'] = 'board.html'
        with open(os.path.join(home, cf.NAME), 'w', encoding='utf-8') as target:
            json.dump(settings, target, ensure_ascii=False)
        cf.reload(home)
        board = cf.LIVE
        with open(board, 'w', encoding='utf-8') as target:
            target.write(bd.assemble(':root{}', '<b id="stat-first">0</b>', '',
                                     {'jobs': [], 'bank': {'items': [], 'cats': ['其他']}}, '{}', '/*app*/'))
        generated = os.path.join(home, 'ship', 'generated.pdf')
        os.makedirs(os.path.dirname(generated), exist_ok=True)
        with open(generated, 'wb') as target:
            target.write(b'generated')
        for directory, filename in (('company-cache', 'company.json'),
                                    ('card-summaries', 'summary.json'),
                                    ('.research', 'round.json')):
            path = os.path.join(home, directory, filename)
            os.makedirs(os.path.dirname(path), exist_ok=True)
            with open(path, 'w', encoding='utf-8') as target:
                target.write('generated')
        with open(os.path.join(home, 'posted-cache.json'), 'w', encoding='utf-8') as target:
            target.write('{}')
        server_app.STATE = board
        listener = ThreadingHTTPServer(('127.0.0.1', 0), server_app.H)
        thread = threading.Thread(target=listener.serve_forever, daemon=True)
        thread.start()
        try:
            with mock.patch.dict(os.environ, {'JOBSALVO_HOME': home}):
                body = json.dumps({'op': 'put', 'item': {
                    't': 'Board check question', 'cat': '其他', 'focus': 'synthetic check',
                    'script': 'synthetic answer', 'stage': 'ok',
                }}, ensure_ascii=False).encode('utf-8')
                request = urllib.request.Request(
                    f'http://127.0.0.1:{listener.server_port}/api/bank', data=body,
                    method='POST', headers={'Origin': f'http://127.0.0.1:{listener.server_port}', 'Content-Type': 'application/json'})
                with urllib.request.urlopen(request, timeout=10) as response:
                    if json.load(response).get('ok') is not True:
                        raise RuntimeError('題庫存檔 API 未成功')
                export = os.path.join(home, 'interview-bank.md')
                with open(export, encoding='utf-8') as source:
                    if 'Board check question' not in source.read():
                        raise RuntimeError('題庫 Markdown 匯出未更新')
                git = folder_history._git()
                if git:
                    deadline = time.monotonic() + 8
                    while time.monotonic() < deadline:
                        msg = folder_history.status(home)['message']
                        if re.search(r'最近一次 \d{4}-\d{2}-\d{2} \d{2}:\d{2}$', msg):
                            break
                        if msg.startswith('版本紀錄失敗'):
                            raise RuntimeError(msg)
                        time.sleep(0.1)
                    else:
                        raise RuntimeError('題庫存檔沒有產生 Git commit')
                    tracked = folder_history._run(git, home, 'ls-files').stdout.splitlines()
                    ignored_generated = {'ship/generated.pdf', 'company-cache/company.json',
                                         'card-summaries/summary.json', '.research/round.json',
                                         'posted-cache.json'}
                    if ('board.html' not in tracked or 'interview-bank.md' not in tracked
                            or ignored_generated.intersection(tracked)):
                        raise RuntimeError('Git 記錄沒有包含題庫與 Markdown 匯出,或包含了可重建產物')
                    if folder_history._run(git, home, 'remote', '-v').stdout:
                        raise RuntimeError('資料夾版本庫不應有遠端')
                with mock.patch.object(folder_history, '_git', return_value=None):
                    if settings_api.get()['git_history']['message'] != '沒有版本紀錄，因為找不到 git':
                        raise RuntimeError('設定頁沒有說明 Git 不存在')

            # 已經是 git repo 的資料夾三種情況(#301):從舊系統搬來的(repo 根目錄就是資料夾、有 jobsalvo.json、
            # 沒有 remote)要接手照常存版;有 remote、只是別的 repo 的子資料夾不存,設定頁照實寫原因和怎麼處理
            git = folder_history._git()
            old_identity = ('-c', 'user.name=Old system', '-c', 'user.email=old@example.invalid')
            for case in ('搬來的資料夾', '有 remote', '別的 repo 的子資料夾'):
                with tempfile.TemporaryDirectory(prefix='boardcheck-existing-repo-') as outer:
                    existing_home = os.path.join(outer, 'jobsearch') if case == '別的 repo 的子資料夾' else outer
                    os.makedirs(existing_home, exist_ok=True)
                    folder_history._run(git, outer, 'init', '--initial-branch=main')
                    settings = copy.deepcopy(cf.DEFAULTS)
                    settings['board']['file'] = 'board.html'
                    with open(os.path.join(existing_home, cf.NAME), 'w', encoding='utf-8') as target:
                        json.dump(settings, target, ensure_ascii=False)
                    if case != '別的 repo 的子資料夾':
                        folder_history._run(git, outer, 'add', '-A')
                        folder_history._run(git, outer, *old_identity, 'commit', '-m', 'old system')
                    if case == '有 remote':
                        folder_history._run(git, outer, 'remote', 'add', 'origin',
                                            'https://example.invalid/project.git')
                    with open(os.path.join(existing_home, 'board.html'), 'w', encoding='utf-8') as target:
                        target.write(bd.assemble(':root{}', '<b id="stat-first">0</b>', '',
                                                 {'jobs': []}, '{}', '/*app*/'))
                    commits_before = folder_history._run(git, outer, 'rev-list', '--all', '--count').stdout.strip()
                    cf.reload(existing_home)
                    try:
                        folder_history.flush_now(existing_home)
                        history = settings_api.get()['git_history']
                        commits = folder_history._run(git, outer, 'rev-list', '--all', '--count').stdout.strip()
                        if case == '搬來的資料夾':
                            if not re.search(r'最近一次 \d{4}-\d{2}-\d{2} \d{2}:\d{2}$', history['message']) \
                                    or commits != '2':
                                raise RuntimeError('搬來的資料夾沒有接手存版:' + history['message'])
                        else:
                            word = 'remote' if case == '有 remote' else '子資料夾'
                            if word not in history['message'] or not history.get('fix'):
                                raise RuntimeError(f'{case}:設定頁沒有照實寫原因和怎麼處理:' + history['message'])
                            if commits != commits_before or os.path.isdir(os.path.join(outer, 'jobsearch', '.git')):
                                raise RuntimeError(f'{case}:jobsalvo 不該存版卻存了')
                    finally:
                        cf.reload(home)
        finally:
            listener.shutdown()
            listener.server_close()
            thread.join(timeout=2)
            server_app.STATE = previous_state
            if previous_home is None:
                os.environ.pop('JOBSALVO_HOME', None)
                cf.reload(previous_cf_home)
            else:
                os.environ['JOBSALVO_HOME'] = previous_home
                cf.reload(previous_home)

FIND_CHECKS.append(
 ('找缺紀錄:看得到最近幾輪,說「別再往這找」真的存下來、下一輪 agent 讀得到',"""
   await T.resync();
   var fd=document.getElementById('finddet'); if(fd)fd.open=true; await T.idle();
   var d=document.querySelector('#findrow [data-fold="findmore"]'); if(!d)return '找新職缺那條沒有「找過幾輪」';
   d.open=true;
   var box=document.getElementById('find-rounds'), bad=[];
   if(!box||box.textContent.indexOf('測試方向二')<0){d.open=false; return '面板上沒有最近幾輪';}
   box.querySelector('[data-fmute]').click(); await T.idle();
   var m=(((await T.state())['__research__']||{}).mute)||[];
   if(m.indexOf('測試方向二')<0)bad.push('按了「別再往這找」沒存進去');
   var u=document.querySelector('#snack .snack-undo'); if(u)u.click(); else bad.push('沒有復原');
   await T.idle();
   m=(((await T.state())['__research__']||{}).mute)||[];
   if(m.indexOf('測試方向二')>=0)bad.push('復原後還在');
   d.open=false;
   return bad.join('；');
 """, 'research_round'))



def lazy_resume(board):
    """在副本的待決與準備卡放 PDF 頁圖,語言挑沒有原檔的那個,驗點開才載入。"""
    import board_doc as bd
    def put(d):
        fb=d['fb']
        fid=next((j['id'] for j in d['data']['jobs'] if (fb.get(j['id']) or {}).get('app')=='ready'),None)
        top_id=next((j['id'] for j in d['data']['jobs'] if (fb.get(j['id']) or {}).get('app')=='ready' and j['id']!=fid),None)
        prep_id=next((j['id'] for j in d['data']['jobs'] if (fb.get(j['id']) or {}).get('app')=='prep'),None)
        if not fid or not top_id or not prep_id: return bd.SKIP
        page='data:image/png;base64,iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR4nGP4z8DwHwAFAAH/iZk9HQAAAABJRU5ErkJggg=='
        for j in d['data']['jobs']:
            if j['id'] in (fid,prep_id):
                j['resume']={'recommend':'board-check','lang':'en',
                             'variants':{'en-board-check':{'pages':[page]}}}
            elif j['id']==top_id:
                j['resume']={'recommend':'board-check','lang':'en','pages':[page],
                             'variants':{'en-board-check':{'motive':{'txt':'混合舊資料'}}}}
        for jid in (fid,top_id,prep_id):
            f=fb.get(jid) or {}; f.pop('lang',None); f.pop('variant',None); f.pop('resume_id',None); fb[jid]=f
        return {'fid':fid,'top_id':top_id,'prep_id':prep_id}
    got=bd.rewrite(put,board,by='board_check')
    return {} if got is bd.SKIP else got

LAZY_CHECKS: list[tuple] = [
 ('履歷預覽不跟著頁面一起送,點「📄」才抓,抓到就打開',"""
   if(!P.fid)return '副本上沒有種好的卡';
   await T.resync();
   var bad=[], j=(await fetch('/api/jobs').then(function(r){return r.json();})).jobs.filter(function(x){return x.id===P.fid;})[0];
   var v=(((j||{}).resume||{}).variants||{})['en-board-check']||{};
   if(v.pages)bad.push('/api/jobs 還是把 PDF 頁圖送出去了');
   if(v.pages_n!==1)bad.push('/api/jobs 沒留 PDF 頁數記號');
   document.querySelector('[data-tab="ready"]').click(); await T.idle();
   var hs=document.querySelectorAll('#app .cohead'), c=null;
   for(var i=0;i<hs.length&&!c;i++){hs[i].click(); c=T.card(P.fid); if(!c)hs[i].click();}
   if(!c)return bad.concat('找不到那張卡').join('；');
   var b=c.querySelector('.rz-open[data-rz]');
   if(!b)return bad.concat('卡上沒有「📄」(抽掉全文之後看不出有預覽)').join('；');
   b.click();
   var ok=await T.until(function(){var m=document.getElementById('rzmodal');
     var img=m&&m.querySelector('img'); return m&&m.style.display!=='none'&&img&&img.complete&&img.naturalWidth>0;});
   if(!ok)bad.push('點了「📄」沒有抓回 PDF 頁圖並載入');
   var x=document.querySelector('#rzmodal .rzm-x'); if(x)x.click();
   document.querySelector('[data-tab="prep"]').click(); await T.idle();
   var pc=T.card(P.prep_id);
   if(!pc){var ph=document.querySelectorAll('#app .cohead');
     for(var q=0;q<ph.length&&!pc;q++){ph[q].click();pc=T.card(P.prep_id);if(!pc)ph[q].click();}}
   if(!pc)bad.push('找不到準備區的 PDF 測試卡');
   else if(!pc.querySelector('.stage-ok'))bad.push('準備區已有 PDF 履歷仍被當成還沒產出');
   else if(!pc.querySelector('[data-adv="ready"]'))bad.push('準備區有 PDF 履歷卻沒有放行按鈕');
   document.querySelector('[data-tab="none"]').click();
   return bad.join('；');
 """, 'lazy_resume'),
 ('舊形狀履歷頁圖也只在點「📄」後載入',"""
   if(!P.top_id)return '找不到舊形狀測試卡';
   await T.resync();
   var bad=[], j=(await fetch('/api/jobs').then(function(r){return r.json();})).jobs.filter(function(x){return x.id===P.top_id;})[0];
   var rz=(j||{}).resume||{};
   if(rz.pages)bad.push('/api/jobs 還是帶著舊形狀頁圖');
   if(rz.pages_n!==1)bad.push('/api/jobs 沒留下舊形狀頁數');
   document.querySelector('[data-tab="ready"]').click(); await T.idle();
   var c=T.card(P.top_id), hs=document.querySelectorAll('#app .cohead');
   for(var i=0;i<hs.length&&!c;i++){hs[i].click();c=T.card(P.top_id);if(!c)hs[i].click();}
   if(!c)return bad.concat('找不到舊形狀測試卡').join('；');
   var b=c.querySelector('.rz-open[data-rz]');
   if(!b)return bad.concat('舊形狀頁圖沒有「📄」').join('；');
   b.click();
   var ok=await T.until(function(){var m=document.getElementById('rzmodal'), img=m&&m.querySelector('img');
     return m&&m.style.display!=='none'&&img&&img.complete&&img.naturalWidth>0;});
   if(!ok)bad.push('舊形狀頁圖沒有載入');
   var x=document.querySelector('#rzmodal .rzm-x'); if(x)x.click();
   document.querySelector('[data-tab="none"]').click();
   return bad.join('；');
 """, 'lazy_resume'),
]
CHECKS=CHECKS+LAZY_CHECKS

# ---- 流程按鍵:不靠人想到情境,每一顆都按一遍,檢查永遠要成立的事 ----
# 他在實際用的時候抓到的:按了「送去準備」卡片還留在喜歡(一張卡算在兩個分頁)、⋯ 選單寫 1 張卻搬了 5 張。
# 這類問題的共同點是「同一件事有兩份規則」,所以檢查的是規則之間要對得上,不是某一個情境。
FLOW_INV = r"""
   function inv(){var F=window.__jobsalvoFlow; if(!F)return ['看板沒有提供流程檢查介面'];
     var c=F.counts(), ks=['none','like','meh','dislike','grow','techerr','prep','ready','ship','sent','rm'], bad=[];
     var sum=ks.reduce(function(a,k){return a+(c[k]||0);},0)+F.hidden();
     if(sum!==F.total())bad.push('各分頁加起來 '+sum+' 張,實際 '+F.total()+' 張(有卡算兩次或沒算到)');
     var find=c.none+c.like+c.meh+c.dislike+c.grow+c.techerr;
     if(c.all!==find)bad.push('「全部」'+c.all+' 張,各表態分頁加起來 '+find+' 張');
     [].forEach.call(document.querySelectorAll('#tabs .tab'),function(t){var k=t.getAttribute('data-tab'), n=t.querySelector('.n');
       if(n&&ks.indexOf(k)>=0&&+n.textContent!==(c[k]||0))bad.push('分頁「'+k+'」寫 '+n.textContent+',實際 '+(c[k]||0));});
     return bad;}
   function openTab(tab){var t=document.querySelector('#tabs [data-tab="'+tab+'"]'); if(!t)throw new Error('找不到「'+tab+'」分頁'); t.click();
     [].slice.call(document.querySelectorAll('#app .cohead')).slice(0,3).forEach(function(h){if(!h.parentNode.open)h.click();});
     return true;}
"""
FLOW_CHECKS: list[tuple] = [
 ('流程按鍵:每個流程分頁、每張卡的每顆流程按鈕按一遍,每張卡只算在一個分頁、按了會離開這一頁、復原回到原樣', FLOW_INV + r"""
   var bad=inv(), clicks=0, tabs=['none','like','meh','grow','prep','ready','ship','sent','techerr'];
   // 後台回話慢(CI 比較慢、#344 那次紅就是):存檔的回話一律慢 0.3 秒,檢查還是要等後台回了才看,不是靠剛好夠快
   var of=window.fetch; window.fetch=function(u){var p=of.apply(this,arguments);
     return String(u).indexOf('/api/save')>=0?p.then(function(r){return new Promise(function(ok){setTimeout(function(){ok(r);},300);});}):p;};
   // 同一頁上的兩句話不能打架:有卡被擋住,就不能同時說「這一階段都過關」
   for(const tab of ['ready','ship']){
     openTab(tab); await T.idle();
     var txt=document.getElementById('app').textContent, held=(txt.match(/(\d+) 張(沒過驗收|還不能往下走)/)||[])[1];
     if(+held>0&&/都過關/.test(txt))bad.push(tab+':同一頁寫了「'+held+' 張擋住」又寫「都過關」');}
   for(const tab of tabs){
     openTab(tab); await T.idle();
     var ids=[].slice.call(document.querySelectorAll('#app article[data-fid]')).slice(0,3).map(function(a){return a.getAttribute('data-fid');});
     for(const fid of ids){
       var card=T.card(fid); if(!card)continue;
       var sels=[].slice.call(card.querySelectorAll('.stage-b[data-adv],.stage-b[data-back],[data-err],[data-errback]')).map(function(x){
         return x.hasAttribute('data-adv')?'[data-adv="'+x.getAttribute('data-adv')+'"]':x.hasAttribute('data-back')?'[data-back="'+x.getAttribute('data-back')+'"]':
           x.hasAttribute('data-errback')?'[data-errback]':'[data-err]';});
       for(const sel of sels){
         openTab(tab); await T.idle();
         var c2=T.card(fid), b=c2&&c2.querySelector(sel); if(!b||b.disabled)continue;
         var before=window.__jobsalvoFlow.fb(fid), where=tab+' '+fid.slice(-12)+' '+sel;
         b.click(); clicks++; await T.frame(); await T.idle();   // 按下去等後台回話(#343):不寫死秒數,後台慢就多等
         inv().forEach(function(x){bad.push(where+':'+x);});
         var now=window.__jobsalvoFlow.tabOf(fid);
         if(now!==tab&&T.card(fid))bad.push(where+':卡已經到「'+now+'」,卻還留在這一頁');
         var u=document.querySelector('#snack.on .snack-undo');
         if(!u){bad.push(where+':按了沒有復原'); continue;}
         u.click(); await T.frame(); await T.idle();
         inv().forEach(function(x){bad.push(where+' 復原後:'+x);});
         var after=window.__jobsalvoFlow.fb(fid);
         ['s','app','rm','approve','sent_at','oc'].forEach(function(k){
           if(JSON.stringify(before[k])!==JSON.stringify(after[k]))bad.push(where+':復原後 '+k+' 沒回到原樣('+JSON.stringify(before[k])+' → '+JSON.stringify(after[k])+')');});
       }
     }
   }
   await T.idle(); window.fetch=of; openTab('none');
   if(clicks<8)bad.push('只按到 '+clicks+' 顆,示範看板的卡不夠驗');
   return bad.slice(0,8).join('；');
 """),
 ('流程按鍵:公司 ⋯「這家全部送去準備履歷中(N)」寫幾張就搬幾張', FLOW_INV + r"""
   var bad=[], done=false;
   for(const tab of ['like','none','meh','grow']){
     openTab(tab); await T.idle();
     var btn=document.querySelector('#app [data-coprep]'); if(!btn)continue;
     var n=+((btn.textContent.match(/（(\d+)）/)||[])[1]||0), c0=window.__jobsalvoFlow.counts().prep;
     btn.click(); await T.idle();
     var moved=window.__jobsalvoFlow.counts().prep-c0;
     if(moved!==n)bad.push(tab+':按鈕寫 '+n+' 張,實際搬了 '+moved+' 張');
     inv().forEach(function(x){bad.push(tab+':'+x);});
     T.press('#snack.on .snack-undo'); await T.idle();
     if(window.__jobsalvoFlow.counts().prep!==c0)bad.push(tab+':復原後準備履歷中的張數沒回去');
     done=true; break;
   }
   await T.idle(); openTab('none');
   if(!done)bad.push('示範看板上找不到「這家全部送去準備履歷中」可以驗');
   return bad.join('；');
 """),
 ('流程按鍵:流程裡的卡標成出錯了,在「🔧 出錯了」按「放回原處」回到原本的心情和階段(可以復原)', FLOW_INV + r"""
   var bad=[], F=window.__jobsalvoFlow;
   if(!openTab('prep'))return '沒有準備履歷中的卡可以驗'; await T.idle();
   var a=document.querySelector('#app article[data-fid]'); if(!a)return '準備履歷中沒有卡';
   var fid=a.getAttribute('data-fid'), before=F.fb(fid), er=a.querySelector('[data-err]');
   if(!er)return '準備履歷中的卡沒有「🔧 標成出錯了」';
   er.click(); await T.idle();
   if(F.fb(fid).s!=='techerr')return '按了沒標成出錯了';
   openTab('techerr'); await T.idle();
   var c=T.card(fid), b=c&&c.querySelector('[data-errback]');
   if(!b){await T.idle(); openTab('none'); return '「出錯了」頁的卡上沒有「放回原處」';}
   if(before.s&&b.textContent.indexOf({like:'喜歡',meh:'普通',dislike:'不喜歡',grow:'差一點'}[before.s]||before.s)<0)
     bad.push('按鈕沒講會放回哪個心情:'+b.textContent.trim());
   b.click(); await T.idle();
   var now=F.fb(fid);
   if(now.app!==before.app||(now.s||'')!==(before.s||''))bad.push('放回原處沒回到原本的心情和階段('+JSON.stringify([before.s,before.app])+' → '+JSON.stringify([now.s,now.app])+')');
   if('s0' in now||'app0' in now)bad.push('放回之後還留著 s0/app0');
   if(!now.live_ok)bad.push('放回之後沒記「頁面沒壞」(live_ok),要寄的檔案會一直被失效標記擋住');
   if(T.card(fid))bad.push('放回之後卡還留在「出錯了」頁');
   inv().forEach(function(x){bad.push(x);});
   var u=document.querySelector('#snack.on .snack-undo'); if(!u)bad.push('放回原處沒有復原'); else {u.click(); await T.idle();}
   var back=F.fb(fid);
   if(back.s!=='techerr'||back.app||back.live_ok)bad.push('按復原沒回到「出錯了」:'+JSON.stringify(back));
   // 收回原樣:放回原處再把 live_ok 拿掉,等於從沒標過
   openTab('techerr'); await T.idle(); var b2=T.card(fid)&&T.card(fid).querySelector('[data-errback]');
   if(b2){b2.click(); await T.idle();}
   await T.idle(); await T.put(fid,before);
   await T.resync(); openTab('none');
   return bad.join('；');
 """),
 ('流程按鍵:流程裡的卡改成不喜歡,一起退出流程(可以復原)', FLOW_INV + r"""
   var bad=[];
   if(!openTab('prep'))return '沒有準備履歷中的卡可以驗'; await T.idle();
   var a=document.querySelector('#app article[data-fid]'); if(!a)return '準備履歷中沒有卡';
   var fid=a.getAttribute('data-fid'), before=window.__jobsalvoFlow.fb(fid);
   var dis=a.querySelector('.fb-b[data-s="dislike"]'); if(!dis)return '準備履歷中的卡沒有表態按鈕';
   dis.click(); await T.idle();
   if(T.snack().indexOf('改成不喜歡,這張一起退出流程了')<0)bad.push('非讀卡模式的離開流程訊息變了');
   if(window.__jobsalvoFlow.fb(fid).app)bad.push('改成不喜歡還留在流程裡(app='+window.__jobsalvoFlow.fb(fid).app+')');
   inv().forEach(function(x){bad.push(x);});
   var u=document.querySelector('#snack.on .snack-undo'); if(!u)bad.push('沒有復原'); else {u.click(); await T.idle();}
   var after=window.__jobsalvoFlow.fb(fid);
   if(after.app!==before.app||(after.s||'')!==(before.s||''))bad.push('復原後沒回到原樣');
   await T.idle(); openTab('none');
   return bad.join('；');
 """),
]
CHECKS=CHECKS+FLOW_CHECKS

# 介面一致性(可用性原則的「一致性」「使用者能控制」):同一件事在不同地方長得不一樣、不同的事長得一樣,
# 都是他實際用的時候抓到的。寫成檢查:每一頁、每個公司選單、每張卡的按鈕都看一遍。
UX_INV = FLOW_INV + r"""
   // 同一個概念只能有一個圖示(分頁、按鈕、選單、標籤全部算)。圖示是 board.js 的 ic() 畫的 svg.ic,名字在 data-i;
   // 按鈕開頭還是 emoji 字元的也算錯:介面圖示只用同一套單色線條圖示。
   var ICON={'喜歡':'thumbs-up','普通':'meh','不喜歡':'thumbs-down','差一點':'trending-up','移除':'trash-2','已移除':'trash-2','封鎖':'ban','已封鎖':'ban','出錯了':'wrench'};
   function iconIssues(where){var bad=[];
     [].forEach.call(document.querySelectorAll('#tabs .tab, #app button, #app .more-m button, #ctlbar button, .ctl-act'),function(el){
       var t=(el.textContent||'').replace(/\s+/g,' ').trim(), m=t.match(/^(\S*?)\s*(不喜歡|喜歡|普通|差一點|已移除|移除|已封鎖|封鎖|出錯了)(?=[\s\d(（]|$)/);
       if(!m)return;
       if(m[1]){if(!/[\w一-鿿]/.test(m[1]))bad.push(where+':「'+t.slice(0,16)+'」開頭還是 '+m[1]+',介面圖示要用 ic()');
         return;}                                     // 開頭是別的字(「這家全部移除」)不算
       var ic=el.querySelector('svg.ic'), want=ICON[m[2]], got=ic&&ic.getAttribute('data-i');
       if(want&&got&&got!==want)bad.push(where+':「'+t.slice(0,16)+'」用 '+got+',「'+m[2]+'」別處是 '+want);});
     return bad;}
   // 按鈕、選單項目的字不能被擠成兩行
   // 量法:暫時不准換行,高度變矮 = 原本被擠成兩行(數字小標字級不同,不能數文字的上緣)
   function wrapIssues(where){var bad=[];
     [].forEach.call(document.querySelectorAll('#tabs .tab, #app .more-m:not([hidden]) button, #app .stage-b, #app .auto-take'),function(el){
       if(!el.offsetParent)return; var h=el.getBoundingClientRect().height, ws=el.style.whiteSpace;
       el.style.whiteSpace='nowrap'; var h2=el.getBoundingClientRect().height; el.style.whiteSpace=ws;
       if(h-h2>4)bad.push(where+':「'+el.textContent.trim().slice(0,18)+'」擠成兩行');});
     return bad;}
"""

UX_CHECKS: list[tuple] = [
 # 瀏覽器上一頁、下一頁(手機的返回手勢):在看板的分頁之間走,帶回當時的搜尋字和捲到的位置;以前按一下就離開看板(#537)
 ('瀏覽器上一頁、下一頁回到前後看的分頁,搜尋字和捲到的位置照舊;開著視窗時先關視窗,設定沒存先問',r"""
   var bad=[], on=function(){return (document.querySelector('#tabs .tab.on')||document.querySelector('.tab.on')||{getAttribute:function(){return '';}}).getAttribute('data-tab');};
   var go=async function(k){document.querySelector('[data-tab="'+k+'"]').click(); await T.idle();};
   var at=function(k){return T.until(function(){return on()===k;},5000);};
   document.body.style.minHeight='3000px';       // 示範資料的公司都收著,頁面不夠長
   await go('all'); window.scrollTo(0,400); await T.frame(); var y=window.pageYOffset;
   if(y<200)return '捲不動,驗不到捲動位置('+y+')';
   await go('sent'); await go('cfg');
   history.back(); if(!await at('sent'))return '按上一頁沒回到「已投出」,停在 '+on();
   history.back(); if(!await at('all'))return '再按上一頁沒回到「全部」,停在 '+on();
   if(!await T.until(function(){return Math.abs(window.pageYOffset-y)<60;},3000))bad.push('回到「全部」沒回到剛才捲到的位置('+y+' → '+window.pageYOffset+')');
   history.forward(); if(!await at('sent'))bad.push('按下一頁沒回到「已投出」,停在 '+on());
   // 離開時打著的搜尋字跟著那一頁回來
   await go('all'); var q=document.getElementById('q'), typed=(document.querySelector('#app .coname')||{textContent:'a'}).textContent.trim().slice(0,3).toLowerCase();
   T.type(q,typed); await T.idle(); await go('sent'); T.type(q,''); await T.idle();
   history.back(); if(!await at('all')||!await T.until(function(){return q.value===typed;},3000))bad.push('回到「全部」,搜尋字不是離開時的「'+typed+'」:'+q.value);
   T.type(q,''); await T.idle();
   // 開著視窗:先關視窗,人留在原頁
   await go('cfg'); var num=await T.until(function(){return document.querySelector('#app [data-cf="flow.fill_max"]');},8000);
   if(!num)return bad.concat('設定頁沒有「最多停幾張」').join('；');
   T.type(num,'7'); num.dispatchEvent(new Event('change',{bubbles:true})); await T.idle();
   history.back();
   var ask=await T.until(function(){return document.querySelector('#rzmodal.cfgleave [data-cfleave="stay"]');},5000);
   if(!ask||on()!=='cfg')return bad.concat('設定有改動沒存,按上一頁沒有先問(停在 '+on()+')').join('；');
   history.back();
   if(!await T.until(function(){return document.getElementById('rzmodal').style.display!=='flex';},5000)||on()!=='cfg')bad.push('開著視窗按上一頁,沒有只關視窗(停在 '+on()+')');
   history.back(); ask=await T.until(function(){var m=document.getElementById('rzmodal'); return m.style.display==='flex'&&m.querySelector('[data-cfleave="drop"]');},5000);
   if(!ask)return bad.concat('關掉視窗後再按上一頁,沒有再問').join('；');
   ask.click(); if(!await at('all'))bad.push('放棄改動後沒到上一頁,停在 '+on());
   return bad.join('；');
 """),
 ('介面一致性:同一個概念只有一個圖示、按鈕與選單的字不擠成兩行(每一頁、打開公司選單看一遍)', UX_INV + r"""
   var bad=[], tabs=['none','like','meh','dislike','grow','all','prep','ready','ship','sent','techerr','rm'];
   bad=bad.concat(iconIssues('分頁列'));
   for(const tab of tabs){
     openTab(tab); await T.idle();
     var mb=document.querySelector('#app .corow>.more>.more-b'); if(mb){mb.click(); await T.idle();}
     bad=bad.concat(iconIssues(tab), wrapIssues(tab));
     if(mb)document.body.click();}
   openTab('none'); document.body.click(); await T.idle();
   return [...new Set(bad)].slice(0,12).join('；');
 """),
 ('介面一致性:不同的按鈕不通到同一個地方(捷徑要講清楚它通到哪一頁)', UX_INV + r"""
   var bad=[], names={};
   [].forEach.call(document.querySelectorAll('#tabs .tab'),function(t){names[t.getAttribute('data-tab')]=t.textContent.replace(/[\d\s⚠△]+$/,'').replace(/^[^\w\u4e00-\u9fff]+/,'').trim();});
   // 先封鎖一家,「🚫 已封鎖」那顆才會出現;檢查完解除
   openTab('none'); await T.idle();
   var mb=document.querySelector('#app .corow>.more>.more-b'); if(mb){mb.click(); await T.idle();}
   var blk=document.querySelector('#app .more-m:not([hidden]) [data-block]'), co=blk&&blk.getAttribute('data-block');
   if(blk){blk.click(); await T.idle();}
   var go=document.querySelectorAll('[data-gotab]'); if(!go.length)bad.push('首頁沒有任何跳到別頁的捷徑,這條沒驗到');
   [].forEach.call(go,function(b){var k=b.getAttribute('data-gotab'), t=b.textContent.trim();
     if(names[k]&&t.indexOf(names[k])<0)bad.push('「'+t.slice(0,16)+'」按下去是「'+names[k]+'」那一頁');});
   if(!co)bad.push('示範看板沒有公司可以封鎖,這條沒驗到');
   else{
     // 「🚫 已封鎖」點開要看得到封鎖名單、能從那裡解除;解除之後這一家回到看板
     var chip=document.querySelector('[data-blocklist]'); if(chip){chip.click(); await T.idle();}
     var box=document.getElementById('rzmodal'), m2=box&&[].find.call(box.querySelectorAll('.cohead'),function(h){return h.textContent.indexOf(co)>=0;});
     if(!m2)bad.push('「🚫 已封鎖」點開沒看到封鎖名單裡的「'+co+'」');
     var mb2=m2&&m2.querySelector('.more-b'); if(mb2){mb2.click(); await T.idle();}
     var ub=box&&box.querySelector('[data-unblock="'+co+'"]');
     if(ub){ub.click(); await T.idle();} else bad.push('封鎖名單裡沒有「解除封鎖」');
     if((window.__jobsalvoFlow||{}).hidden&&window.__jobsalvoFlow.hidden()>0)bad.push('解除封鎖之後還有卡被藏著');
     if(typeof closeModal==='function')closeModal(); var x=document.querySelector('#rzmodal .rzm-x'); if(x)x.click();}
   return bad.join('；');
 """),
 ('介面一致性:卡片上能按的動作,公司那一列都有「這家全部」的版本', UX_INV + r"""
   var bad=[];
   for(const tab of ['none','like','meh','dislike','grow']){
     openTab(tab); await T.idle();
     var g=document.querySelector('#app details.cogrp'); if(!g)continue;
     var cards=g.querySelectorAll('article[data-fid]'); if(!cards.length)continue;
     var cardTxt=[].map.call(cards,function(c){return c.textContent;}).join(' ');
     var menu=g.closest('.corow').querySelector(':scope>.more>.more-m'), mt=menu?menu.textContent:'';
     if(/送去準備履歷/.test(cardTxt)&&!/這家全部送去準備履歷/.test(mt))bad.push(tab+':卡片能送去準備履歷,公司選單沒有「這家全部送去準備履歷」');
     if(cards[0].querySelector('[data-rm="1"]')&&!/這家全部移除/.test(mt))bad.push(tab+':卡片能移除,公司選單沒有「這家全部移除」');}
   openTab('none'); await T.idle();
   return bad.join('；');
 """),
 ('介面一致性:會自動派 agent、會定時跑的,每一個都有勾選框可以關', r"""
   var bad=[]; document.querySelector('[data-tab="cfg"]').click(); await T.idle();
   var f=document.querySelector('[data-fold="cfg:flow"]'); if(!f)return '設定頁沒有自動流程那一塊';
   if(!f.open)f.querySelector('summary').click(); await T.idle();
   var labels=[].map.call(f.querySelectorAll('label'),function(l){return l.querySelector('input[type=checkbox]')?l.textContent:'';}).join('｜');
   [['按「喜歡」就送去準備','按讚就送去準備'],['自動準備履歷','新卡自動準備履歷'],['自動進「可以投了」','驗收過自動進可以投了'],
    ['填表','進可以投了就讓 agent 填表'],['查應徵進度','每天自動查應徵進度']].forEach(function(x){
     if(labels.indexOf(x[0])<0)bad.push('「'+x[1]+'」沒有勾選框可以關');});
   document.querySelector('[data-tab="none"]').click(); await T.idle();   // 回到看板,後面的檢查從這裡開始
   return bad.join('；');
 """),
]
# 可以後悔(可用性原則「使用者能控制」):會改資料的按鈕,按下去都要給「復原」,按了要回到原樣
UX_CHECKS.append(
 ('介面一致性:卡片和公司選單上會改資料的按鈕,按了都有「復原」,按復原回到原樣', UX_INV + r"""
   var bad=[], tried=0;
   function snap(){var F=window.__jobsalvoFlow; return JSON.stringify(F.counts())+'|'+(window.__jobsalvoFlow.hidden());}
   async function tryOne(where, getBtn, key){
     var b=getBtn(); if(!b||b.disabled)return; tried++;
     var before=snap(), fid=(b.closest('article')||{}).getAttribute&&b.closest('article').getAttribute('data-fid');
     var f0=fid?JSON.stringify(window.__jobsalvoFlow.fb(fid)):'';
     var sn=document.getElementById('snack'); if(sn)sn.className='';
     b.click(); await T.frame(); await T.idle();   // 按下去要等後台回話(#343)
     var u=document.querySelector('#snack.on .snack-undo');
     if(!u){
       // 沒跳復原也可以:卡片留在原地,按原本那顆就回去(表態就是這樣,一次標很多張不用每次跳提示)
       var c=fid&&T.card(fid), was=fid?(JSON.parse(f0).s||''):'';
       var back=c&&c.querySelector(was?'[data-s="'+was+'"]':'[data-s].on');
       if(!back){bad.push(where+'「'+key+'」按了'+(c?'改不回去':'卡片就不見了')+',又沒有復原'); return;}
       back.click(); await T.idle();
       if((window.__jobsalvoFlow.fb(fid).s||'')!==was)bad.push(where+'「'+key+'」在原地按回去沒回到原樣');
       return;}
     u.click(); await T.frame(); await T.idle();
     // 比存檔會留下的樣子(空字串、空陣列、空物件都算沒有,後台存的時候就拿掉了)
     function lean(v){if(v===null||v===undefined||v==='')return null; if(Array.isArray(v))return v.length?v:null;
       if(typeof v==='object'){var o={},n=0; Object.keys(v).sort().forEach(function(k){var x=lean(v[k]); if(x!==null){o[k]=x;n++;}}); return n?o:null;} return v;}
     var f1=fid?JSON.stringify(lean(window.__jobsalvoFlow.fb(fid))):'', s1=snap();
     if(s1!==before||(fid&&f1!==JSON.stringify(lean(JSON.parse(f0)))))bad.push(where+'「'+key+'」按復原沒回到原樣'+(s1!==before?'('+before+' → '+s1+')':'('+f0+' → '+f1+')'));}
   for(const tab of ['none','like','meh','dislike','grow']){
     openTab(tab); await T.idle();
     var card=document.querySelector('#app article[data-fid]'); if(!card)continue;
     var fid=card.getAttribute('data-fid'), q=function(sel){return function(){var c=T.card(fid); return c&&c.querySelector(sel);};};
     for(const sv of ['like','meh','dislike','grow']){openTab(tab); await T.idle(); await tryOne(tab,q('[data-s="'+sv+'"]:not(.on)'),'表態 '+sv);}
     openTab(tab); await T.idle(); await tryOne(tab,q('[data-rm="1"]'),'移除');
     openTab(tab); await T.idle(); await tryOne(tab,q('[data-err]'),'出錯了');
     for(const act of ['data-coprep','data-corm','data-block']){
       openTab(tab); await T.idle();
       var mb=document.querySelector('#app .corow>.more>.more-b'); if(mb){mb.click(); await T.idle();}
       await tryOne(tab,function(){return document.querySelector('#app .more-m:not([hidden]) ['+act+']');},act.replace('data-',''));
       document.body.click();}}
   openTab('none'); await T.idle();
   if(!tried)bad.push('一顆都沒試到(示範看板沒有卡?)');
   return [...new Set(bad)].slice(0,12).join('；');
 """))
# 空畫面(empty state):沒有東西的時候,要講為什麼是空的、下一步怎麼做,不能只寫「沒有」
UX_CHECKS.append(
 ('介面一致性:每一頁空的時候都講下一步怎麼做', UX_INV + r"""
   var bad=[], NEXT=/按|去|到「|先|點|找|貼|標|送|等|打開|設定|上傳|放回|清掉|換/;
   var names={}; [].forEach.call(document.querySelectorAll('#tabs .tab'),function(t){names[t.getAttribute('data-tab')]=t.textContent.trim();});
   for(const tab of ['none','like','meh','dislike','grow','all','prep','ready','ship','sent','iv','techerr','rm']){
     openTab(tab); await T.idle();
     if(document.querySelector('#app article[data-fid], #app details.cogrp, #app .iv-jrow'))continue;     // 不是空的
     var t=(document.getElementById('app').textContent||'').replace(/\s+/g,' ').trim();
     if(!t)bad.push((names[tab]||tab)+':整頁空白');
     else if(!NEXT.test(t))bad.push((names[tab]||tab)+':空的時候只寫「'+t.slice(0,30)+'」,沒講下一步');}
   openTab('none'); await T.idle();
   return bad.join('；');
 """))
# 設定頁的設計原則:每一個輸入都有看得懂的標籤;填錯按儲存要講哪裡錯、不能默默存進去或默默不存
UX_CHECKS.append(
 ('設定頁:每一個輸入都有標籤,填錯按儲存會講哪裡錯', r"""
   var bad=[]; document.querySelector('[data-tab="cfg"]').click(); await T.idle();
   [].forEach.call(document.querySelectorAll('#app details.fold:not([open]) > summary'),function(s){s.click();});
   await T.idle();
   // 標籤交給 axe-core 判(螢幕報讀器認得的才算,只有淡字提示不算)
   if(!window.axe)bad.push('axe-core 沒載入');
   else{var ax=await axe.run(document.getElementById('app'),{runOnly:['label','select-name','button-name','aria-input-field-name']});
     ax.violations.forEach(function(v){v.nodes.forEach(function(n){
       bad.push(v.id+':'+n.html.slice(0,90));});});}
   // 填錯:最多停幾張填成字,按儲存
   var fm=document.querySelector('#app [data-cf="flow.fill_max"]');
   if(!fm)bad.push('找不到「最多停幾張」那一格');
   else{fm.value='很多張'; fm.dispatchEvent(new Event('input',{bubbles:true})); fm.dispatchEvent(new Event('change',{bubbles:true}));
     var sv=document.querySelector('[data-cfsave]'); sv.click(); await T.idle();
     var said=(document.getElementById('cfg-st')||{}).textContent+' '+T.snack();
     if(!/數字/.test(said))bad.push('填錯按儲存,沒講哪裡錯(看到:'+said.trim().slice(0,60)+')');
     var st=await fetch('/api/settings').then(function(r){return r.json();});
     if(String((st.effective.flow||{}).fill_max)==='很多張')bad.push('填錯的值被存進去了');
     // 放回去,不留給後面的檢查
     if(typeof cfgLoad==='function')cfgLoad(function(){});}
   document.querySelector('[data-tab="none"]').click(); await T.idle();
   return [...new Set(bad)].slice(0,10).join('；');
 """))
# 效能(RAIL:按下去 0.1 秒內要有反應)。示範看板只有十幾張;CI 另外拿 demo.py --extra 400 的大看板跑這一條
UX_CHECKS.append(
 ('效能:切分頁、表態、展開公司都在 0.2 秒內畫完(大看板)', UX_INV + r"""
   var bad=[], worst={};
   function time(label, fn){var t=performance.now(); fn(); var ms=performance.now()-t; worst[label]=Math.max(worst[label]||0,ms);}
   for(const tab of ['none','all','like','prep','ready','ship','sent']){
     var t=document.querySelector('#tabs [data-tab="'+tab+'"]'); if(!t)throw new Error('找不到分頁');
     time('切分頁',function(){t.click();}); await T.frame();}
   document.querySelector('#tabs [data-tab="all"]').click(); await T.idle();
   var hs=[].slice.call(document.querySelectorAll('#app .cohead')).slice(0,5);
   for(const h of hs){time('展開公司',function(){h.click();}); await T.frame();}
   var b=document.querySelector('#app article[data-fid] [data-s="meh"]:not(.on)');
   if(b){time('表態',function(){b.click();}); await T.frame(); var b2=b.closest('article').querySelector('[data-s="meh"]'); if(b2)b2.click();}
   var n=(window.__jobsalvoFlow||{}).total?window.__jobsalvoFlow.total():0;
   Object.keys(worst).forEach(function(k){if(worst[k]>200)bad.push(k+' 花了 '+Math.round(worst[k])+' 毫秒('+n+' 張卡)');});
   console.log('效能 '+n+' 張:'+Object.keys(worst).map(function(k){return k+' '+Math.round(worst[k])+'ms';}).join(', '));
   openTab('none'); await T.idle();
   return bad.join('；');
 """))
CHECKS=CHECKS+UX_CHECKS

PRE={'external_write':external_write,'bank_scripts':bank_scripts,'status_issue':status_issue,'research_round':research_round,
     'lazy_resume':lazy_resume,'xss_job':xss_job}
PRE.update(ANS_PRE)

def website_note_board_check(board):
    import evidence
    url='https://board-check.example/jobs/website-notes'
    round_id='20261026-120000-000001-fill-board-check'
    note={'id':'board-check-website-note-source','host':'board-check.example','text':'測試來源連結',
          'url':url,'date':time.strftime('%Y-%m-%d'),'card_id':url,'round_id':round_id,'author':'agent'}
    path=os.path.join(os.environ['JOBSALVO_HOME'],'website-notes.json')
    with open(path,'w',encoding='utf-8') as f:
        json.dump({'schema_version':1,'hosts':{note['host']:[note]}},f,ensure_ascii=False)
    folder=os.path.join(evidence.flow_dir('fill',board),round_id)     # 填表的一輪放填表流程的夾,筆記記的是卡的網址(#784)
    os.makedirs(folder,exist_ok=True)
    with open(os.path.join(folder,'events.jsonl'),'w',encoding='utf-8') as f:
        f.write('{}\n')
    return {'source_id':note['id']}

PRE['website_note_board_check']=website_note_board_check
PRE['sync_review']=seed_sync_review


def find_claims_board_check(board):
    """看板找缺卡片保留 agent 主張與來源標記,未核對摘要不可被畫成頁面事實。"""
    import board_doc as bd
    import jobrun

    url = 'https://board-check.example/jobs/find-summary-claims'
    fields = {
        name: {'claim': claim, 'raw': f'原頁引用-{name}', 'state': '沒核對到',
               'marks': [{'text': 'agent 說的・沒核對到'}]}
        for name, claim in (('loc', 'Taipei remote'), ('salary', 'NT$80,000'),
                            ('deadline', '2026-12-31'))
    }
    card = {
        'id': url, 'target': 'Platform Engineer · Board Check Research',
        'title': 'Platform Engineer', 'company': 'Board Check Research',
        'cat': '其他', 'chan': '官方', 'note': '4', 'ammo': '', 'bk': False,
        'dead': False, 'added': time.strftime('%Y-%m-%d'),
        'sum': {'loc': 'Taipei remote', 'salary': 'NT$80,000', 'deadline': '2026-12-31'},
        'terms_unknown': ['薪資'],
        'src': {'fit': 4, 'mode': 'dir', 'direction': 'UI-DIRECTION', 'site': 'board-check.example',
                'verification': {'state': 'review', 'fields': {}, 'summary': {'fields': fields}},
                'risk': {'kind': 'ghost', 'why': 'UI-RISK-WHY', 'by': 'agent'},
                'reposts': [{'claim': 'UI-REPOST-WHY', 'raw': 'Old Card｜https://board-check.example/jobs/old',
                             'state': '沒核對到',
                             'marks': [{'source': 'agent 說的', 'text': 'agent 說「UI-REPOST-WHY」'}]},
                            {'url': 'https://board-check.example/jobs/legacy', 'title': 'Legacy', 'mark': '喜歡'}]},
    }
    bd.set_data(lambda data, _fb: data.setdefault('jobs', []).append(card), live=board)
    status_dir = os.path.join(os.path.dirname(board), '.research')
    os.makedirs(status_dir, exist_ok=True)
    jobrun.write(os.path.join(status_dir, 'converge_status.json'), {
        'phase': 'done', 'mode': 'dir', 'direction': 'UI-DIRECTION', 'found': 1,
        'added': 1, 'finished_at': time.time(), 'msg': 'UI-INCOMPLETE-MESSAGE',
    })
    return {'id': url}


PRE['find_claims_board_check'] = find_claims_board_check


def evidence_links_case(board):
    """會動卡的每一種工作各留一輪證據,看板各處都指著它;另一張是升級前的卡,什麼都沒記。"""
    import board_doc as bd
    import evidence

    def left(flow, *cards):
        record = evidence.Round(flow, flow, cards, board)
        record.instruction('給 agent 的指示')
        for name in ('handoff.json', 'agent.log', 'page-1.json', 'shot-1.png'):
            with open(os.path.join(record.dirs[0], name), 'w', encoding='utf-8') as file:
                file.write('{}')
        return record.id
    new, unsure, sent, old = (f'https://board-check.example/jobs/evidence-{name}' for name in ('new', 'unsure', 'sent', 'old'))
    read, fill, submit, nav, cite, sync = left('add', new), left('fill'), left('fill'), left('progress'), left('progress'), left('sync')
    today = time.strftime('%Y-%m-%d')
    jobs = [{'id': url, 'target': 'Engineer · Evidence Check', 'title': 'Engineer', 'company': 'Evidence Check', 'cat': '其他',
             'chan': '官方', 'note': '4', 'ammo': '', 'bk': False, 'dead': False, 'added': today,
             'src': {'fit': 4, 'mode': 'add', 'site': 'board-check.example'}} for url in (new, unsure, sent, old)]
    jobs[0]['src'].update(rounds=[read], verification={
        'state': 'review', 'fields': {}, 'page_status': 'ok', 'page_file': read + '/page-1.json', 'screenshot_file': read + '/shot-1.png'})
    bd.set_data(lambda data, _fb: (data['jobs'].extend(jobs), data.update(research=[
        {'round': today + ' 09:00', 'mode': 'wide', 'judged': 1, 'added': [], 'rounds': [left('find')]}])), live=board)

    def gone_out(checked, submitted):
        reply = {'id': 'bc-r', 'src': '信箱', 'kind': 'interview', 'date': today, 'subject': '面試', 'quote': '面試', **checked}
        return {'app': 'sent', 'ds': 'sent', 'sent_by': 'agent', 'sent_at': today, 'oc': 'iv', 'oc_at': {'iv': today},
                'oc_auto': {'s': 'iv', 'from': '', 'at': today, 'by': 'bc-r', **checked},
                'replies': {'at': today, 'items': [reply], **checked},
                'form': {'plat': '測試', 'at': today, 'f': [], 'lock': 1}, 'apply': {'at': today, 'sent': {'at': today, **submitted}}}
    bd.set_fb(lambda fb: fb.update({
        unsure: _filled('unsure', round_id=fill, submit_fail={'at': today, 'rounds': [submit], 'ev': submit + '/shot-1.png'}),
        sent: gone_out({'rounds': [nav, cite]}, {'rounds': [submit], 'ev': submit + '/shot-1.png'}), old: gone_out({}, {})}), live=board)
    with open(os.path.join(os.environ['JOBSALVO_HOME'], 'profiles.json'), 'w', encoding='utf-8') as file:
        json.dump({'board-check.example': {'zh/' + CHECK_RESUME: {
            'read': 'https://sync.example/one', 'edit': 'https://sync.example/one', 'sync_version': sync,
            'sync_visuals': [{'evidence': sync, 'item': '履歷摘要', 'page_changes': [], 'pages_compared': []}]}}}, file)
    return {'new': new, 'unsure': unsure, 'sent': sent, 'old': old}


PRE['evidence_links_case'] = evidence_links_case

FIND_CHECKS.append(('會動卡的每一種工作,看板都打得開那一輪的指示、交件單、agent 動作紀錄;升級前沒記的照實說沒有', r'''
   var bad=[], OPEN='a[href^="/api/evidence-folder"]';
   async function show(tab){document.querySelector('[data-tab="'+tab+'"]').click(); await T.resync(); await T.idle();
     [].slice.call(document.querySelectorAll('#app .cogrp')).forEach(function(d){if(!d.open)d.querySelector('summary').click();}); await T.idle();}
   // 逐條真的打開:那一頁要有指示、交件單、動作紀錄,每一個檔都點得開
   async function opens(where,root,want,rounds){
     var links=root?[...root.querySelectorAll(OPEN)]:[];
     if(links.length!==want){bad.push(where+'有 '+links.length+' 個「開啟這輪證據」,應該 '+want+' 個'); return;}
     for(const a of links){
       var r=await fetch(a.href), page=new DOMParser().parseFromString(await r.text(),'text/html'), text=page.body.textContent;
       if(!r.ok||page.querySelectorAll('h2').length!==(rounds||1)||
          ['程式給 agent 的指示','agent 交的交件單','agent 的動作紀錄'].some(function(w){return text.indexOf(w)<0;}))bad.push(where+'打開的不是那一輪:'+text.slice(0,80));
       for(const f of page.querySelectorAll('li a'))if(!(await fetch(f.getAttribute('href'))).ok)bad.push(where+'的 '+f.textContent+' 打不開');}}
   async function file(where,root,label){var a=root&&[...root.querySelectorAll('a.ap-shot')].filter(function(x){return x.textContent===label;})[0];
     if(!a||!(await fetch(a.href)).ok)bad.push(where+'的「'+label+'」打不開');}
   await show('none');
   var card=T.card(P.new); await opens('新職缺卡',card,1); await file('新職缺卡',card,'完整程式讀頁證據');
   await opens('找新職缺最近幾輪',document.getElementById('find-rounds'),1);
   await show('ship');
   card=T.card(P.unsure); await opens('送出結果不明的卡',card,1,2); await file('送出結果不明的卡',card,'送出時的截圖');
   await show('sent');
   card=T.card(P.sent); await file('已投出的卡',card,'送出時的截圖');
   var submitted=card&&card.querySelector('.fm-line'); await opens('已投出的卡送出那一行',submitted,1);
   if(card)submitted.remove(); await opens('查應徵進度改的卡',card,3,2);
   card=T.card(P.old); await opens('升級前的卡',card,0);
   if(card&&card.textContent.split('沒有記下這一輪的證據').length!==4)bad.push('升級前的卡沒有說清楚送出、查進度、那一則回音沒有記下證據');
   document.querySelector('[data-tab="cfg"]').click();
   var list=await T.until(function(){return document.querySelector('#app details.cfg-sync-fold');},8000); await opens('同步清單',list,1);
   document.querySelector('[data-tab="none"]').click(); await T.idle();
   return bad.join('；');
''', 'evidence_links_case'))

FIND_CHECKS.append(('找缺卡片把未核對摘要、未知條件、agent 判斷的風險與重貼標明,上一輪交件問題仍看得到', r'''
   document.querySelector('[data-tab="none"]').click(); await T.resync(); await T.idle();
   var bad=[], heads=[...document.querySelectorAll('#app .cohead')];
   var head=heads.find(function(h){return h.textContent.includes('Board Check Research');});
   if(head&&!head.parentNode.open){head.click(); await T.idle();}
   var card=T.card(P.id);
   if(!card)return '找缺的新卡沒有出現在待評估';
   var group=card.closest('details.cogrp'); if(group&&!group.open){group.querySelector('summary').click(); await T.idle();}
   card=T.card(P.id);
   if(card.querySelectorAll('.facts .fact-unverified').length!==3)bad.push('地點、薪資、截止日沒有逐項標「agent 說的・沒核對到」');
   if(!card.textContent.includes('薪資查不到'))bad.push('程式比不了的條件沒有標在卡上');
   if(!card.textContent.includes('agent 判斷：可能是幽靈職缺')||!card.textContent.includes('UI-RISK-WHY'))bad.push('幽靈職缺理由沒有標成 agent 判斷');
   if(!card.textContent.includes('agent 判斷：可能是重貼')||!card.textContent.includes('UI-REPOST-WHY'))bad.push('重貼沒有標成 agent 判斷、附它引的舊卡');
   if(card.textContent.includes('一字不差相同'))bad.push('看板還在說程式比過公司職稱');
   var details=document.getElementById('finddet'); if(details)details.open=true;
   await T.resync();
   var status=(document.getElementById('find-st')||{}).textContent||'';
   if(!status.includes('UI-INCOMPLETE-MESSAGE'))bad.push('上一輪交件問題沒有出現在找缺狀態');
   return bad.join('；');
''', 'find_claims_board_check'))

def find_company_groups_case(board):
    """認不出公司的卡、只差法律字尾的同一家、讀不到頁的卡、貼進來的總表、有錄取機會的卡。"""
    import board_doc as bd
    url = 'https://board-check.example/jobs/group-'

    def job(key, title, company, fit=3, odds=0, why='', fields=(), marks=(), sum_=None, **src):
        return {'id': url + key, 'target': f'{title} · {company}' if company else title or url + key, 'title': title,
                'company': company, 'cat': '其他', 'chan': '官方', 'note': str(fit), 'ammo': '', 'bk': False, 'dead': False,
                'added': time.strftime('%Y-%m-%d'), 'sum': sum_ or {},
                'src': {'fit': fit, 'why': why, 'mode': 'add', 'site': 'board-check.example', **({'odds': odds} if odds else {}),
                        'verification': {'state': 'review', 'fields': {}, 'summary': {'fields': {}}, 'marks': list(marks)}, **src}}
    unread = {'code': 'PAGE_UNREADABLE', 'source': '程式沒比到', 'params': {}, 'text': '那一頁讀不到'}
    cards = [job('unread', '', '', marks=[unread]), job('many', '', '', why='UI-MANY-COMPANIES', not_single=True),
             job('a', 'Data Engineer', '看板檢查科技', fit=5, odds=1, sum_={'co': '做資料'}),
             job('b', 'QA Engineer', '看板檢查科技股份有限公司', fit=4, odds=4, sum_={'co': '做測試'})]
    bd.set_data(lambda data, _fb: data.setdefault('jobs', []).extend(cards), live=board)
    return {'url': url}


PRE['find_company_groups_case'] = find_company_groups_case

FIND_CHECKS.append(('認不出公司的卡收在「其他」、不能封鎖;同一家的另一種寫法有提示、一按併起來;沒摘要的卡說原因;總表說下一步;照機會排', r'''
   document.querySelector('[data-tab="none"]').click(); await T.resync(); await T.idle();
   var bad=[], A='看板檢查科技', B='看板檢查科技股份有限公司';
   function row(n){return [...document.querySelectorAll('#app .corow')].find(function(r){return r.querySelector('.coname').textContent===n;});}
   var other=row('其他'); if(!other)return '沒有「其他」那一組';
   if(!other.textContent.includes('認不出是哪家公司'))bad.push('「其他」沒寫是認不出公司的卡');
   if(other.querySelector('[data-block],[data-comerge],[data-coseed]'))bad.push('「其他」還能當一家公司封鎖、找更多或合併');
   if([...document.querySelectorAll('#app .coname')].some(function(n){return /https?:/.test(n.textContent);}))bad.push('網址被當成一家公司');
   other.querySelector('summary').click(); await T.idle();
   var unread=T.card(P.url+'unread'), many=T.card(P.url+'many');
   if(!unread||!unread.textContent.includes('程式讀不到這個職缺頁'))bad.push('沒摘要的卡沒說是讀不到頁');
   if(!many||!many.textContent.includes('這一頁不是單一職缺')||!many.textContent.includes('UI-MANY-COMPANIES')||!many.textContent.includes('加進新職缺'))bad.push('總表的卡沒說它不是單一職缺、下一步是什麼');
   if(T.card(P.url+'a')||row(A)&&!row(A).textContent.includes('可能就是「'+B+'」'))bad.push('同一家的另一種寫法沒有提示');
   row(A).querySelector('[data-omore]').click(); await T.idle();
   var merge=row(A).querySelector('[data-comerge-to]'); if(!merge)return bad.concat('⋯ 裡沒有直接併到另一種寫法').join('；');
   merge.click(); await T.until(function(){return !row(A);});
   if(row(A)||!row(B)||row(B).querySelector('.con').textContent!=='2')bad.push('按了沒併成一家');
   else{
     row(B).querySelector('summary').click(); await T.idle();
     var card=T.card(P.url+'b'); if(!card||!card.textContent.includes('錄取機會 4/5'))bad.push('卡上沒有錄取機會');
     var pick=async function(v){document.querySelector('#app [data-ctl="sort"]').click(); await T.idle();
       document.querySelector('#ctlmenu .ctlopt[data-val="'+v+'"]').click(); await T.idle();};
     await pick('odds');
     var ids=[...row(B).querySelectorAll('article[data-fid]')].map(function(x){return x.dataset.fid.slice(P.url.length);});
     if(ids.join()!=='b,a')bad.push('「喜歡又有機會」沒把對味 4×機會 4 排在對味 5×機會 1 前面:'+ids);
     await pick('added');}
   var undo=document.querySelector('#snack .snack-undo'); if(undo){undo.click(); await T.until(function(){return !!row(A);});}
   return bad.join('；');
''', 'find_company_groups_case', {'fresh_page': True}))


def find_claims_interview_check(board):
    """記成面試中的找缺卡:沒核對到的摘要與截止日在面試頁也只能標成 agent 說的。"""
    import board_doc as bd

    url = 'https://board-check.example/jobs/find-claims-interview'
    said = {'bar': 'UI-IV-BAR', 'co': 'UI-IV-CO', 'deadline': '2026-01-31 extended'}
    card = {
        'id': url, 'target': 'Platform Engineer · Board Check Interview',
        'title': 'Platform Engineer', 'company': 'Board Check Interview',
        'cat': '其他', 'chan': '官方', 'note': '4', 'ammo': '', 'bk': False,
        'dead': False, 'added': time.strftime('%Y-%m-%d'), 'sum': dict(said),
        'src': {'fit': 4, 'mode': 'dir', 'site': 'board-check.example', 'verification': {
            'state': 'review', 'fields': {}, 'summary': {'fields': {
                name: {'claim': claim, 'raw': '', 'state': '沒核對到',
                       'marks': [{'source': 'agent 說的', 'text': f'agent 說「{claim}」'}]}
                for name, claim in said.items()}}}},
    }
    bd.set_data(lambda data, _fb: data.setdefault('jobs', []).append(card), live=board)
    bd.set_fb(lambda fb: fb.update({url: {'app': 'sent', 'oc': 'iv'}}), live=board)
    return {'id': url}


PRE['find_claims_interview_check'] = find_claims_interview_check

FIND_CHECKS.append(('面試頁的找缺卡:沒核對到的門檻、公司內容標明是 agent 說的,沒核對到的截止日不算死線', r'''
   var t=document.querySelector('[data-tab="iv"]'); if(!t)return '沒有 🎤 面試準備那一籤';
   t.click(); await T.idle();
   var v=document.querySelector('#app [data-ivview="iv"]'); if(v){v.click(); await T.idle();}
   var row=document.querySelector('#app .iv-jrow[data-ivopen="'+P.id+'"]');
   if(!row)return '記成面試中的找缺卡沒有出現在面試清單';
   row.click(); await T.idle();
   var job=document.querySelector('#app .iv-job'); if(!job)return '點進那一場沒看到在面什麼';
   var bad=[];
   if(!job.textContent.includes('UI-IV-BAR')||!job.textContent.includes('UI-IV-CO'))bad.push('面試頁沒有畫出 agent 寫的門檻與公司內容');
   if(job.querySelectorAll('.sum .fact-unverified').length!==2)bad.push('門檻、公司內容沒有逐項標「agent 說的・沒核對到」');
   if(job.textContent.includes('死線已過'))bad.push('沒核對到的截止日被當成死線');
   return bad.join('；');
''', 'find_claims_interview_check'))

CHECKS=CHECKS+SAVE_CHECKS+PREP_CHECKS+FIND_CHECKS+[
  ('設定頁:分類、標籤的關鍵字寫錯,存的時候看到的就是後台拒絕的那一句(看板不自己先擋)',r'''
    var bad=[];
    // 後台會拒絕的那一句:第一個類別的關鍵字寫錯,直接送後台(送不進去,不會存)
    var cur=await fetch('/api/settings').then(function(r){return r.json();});
    var cand=JSON.parse(JSON.stringify(cur.settings||{})); cand.board=cand.board||{};
    cand.board.categories=JSON.parse(JSON.stringify(((cur.effective||{}).board||{}).categories||[]));
    if(!cand.board.categories[0])return '設定裡沒有類別';
    cand.board.categories[0].match='(沒關起來';
    var r=await fetch('/api/settings',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({settings:cand})});
    var want=(await r.json()).msg||'';
    if(r.ok)bad.push('後台收了寫錯的關鍵字');
    var name=cand.board.categories[0].name||'';
    if(want.indexOf('類別「'+name+'」的關鍵字寫法不對')<0)bad.push('後台拒絕的那一句沒講是哪個類別:'+want);
    // 設定頁上同一格寫一樣的,按儲存
    var t=document.querySelector('[data-tab="cfg"]'); if(!t)return '沒有設定頁';
    t.click();
    // 先丟掉這一頁手上舊的那一份(前面幾條可能改過設定),從後台現在的讀起
    var rl=await T.until(function(){return document.querySelector('[data-cfreload]');},8000); if(rl)rl.click(); await T.idle();
    var inp=await T.until(function(){return document.querySelector('[data-cfli="categories|0|match"]');},8000);
    if(!inp)return '設定頁找不到第一個類別的關鍵字格';
    inp.value='(沒關起來'; inp.dispatchEvent(new Event('input',{bubbles:true}));
    document.querySelector('[data-cfsave]').click();
    var sn=await T.until(function(){var s=T.snack()||''; return /沒存成/.test(s)&&s;},8000);
    if(!sn)bad.push('按了儲存沒有講沒存成');
    else if(sn.indexOf(want)<0)bad.push('設定頁講的不是後台拒絕的那一句:'+sn+' / 後台:'+want);
    rl=document.querySelector('[data-cfreload]'); if(rl)rl.click(); await T.idle();   // 放棄這一格的改動
    document.querySelector('[data-tab="none"]').click(); await T.idle();
    return bad.join('；');
  '''),
]



def custom_profile_reminder_cases(board):
    """在看板副本上安排三種投遞方式,檢查提醒只出現在另開客製履歷。"""
    import board_doc as bd
    data = bd.load(board)
    jobs = (data['data'].get('jobs') or [])[:3]
    if len(jobs) < 3:
        raise ValueError('示範看板少於三張卡,無法驗三種投遞方式')
    routes = [
        ({'method': 'platform_profile', 'profile_kind': 'custom',
          'profile_url': 'https://profiles.example/custom'}, True),
        ({'method': 'direct_upload'}, False),
        ({'method': 'platform_profile', 'profile_kind': 'fixed',
          'profile_url': 'https://profiles.example/fixed'}, False),
    ]
    cards = [
        {'id': job['id'], 'reminder': reminder}
        for job, (_delivery, reminder) in zip(jobs, routes)
    ]

    def mut(fb):
        for job, (delivery, _reminder) in zip(jobs, routes):
            entry = fb.setdefault(job['id'], {})
            entry['custom_docs'] = {
                'resume:' + CHECK_RESUME + ':zh': {'status': 'review', 'name': '客製履歷', 'candidate_path': CHECK_CUSTOM},
            }
            entry['resume_id'] = CHECK_RESUME
            entry['lang'] = 'zh'
            entry['app'] = 'ready'
            entry.setdefault('apply', {})['delivery'] = delivery

    # 等你看的那份客製版(「看差異」比它跟原檔):放進副本看板的資料夾(跟檢查用履歷同一條上傳路)
    sandbox('/api/file?path=' + CHECK_CUSTOM, '示範履歷：供看板找缺規矩檢查。\n客製加的一行。'.encode('utf-8'), 'PUT',
            {'User-Agent': 'board-check'}, raw=True)
    bd.set_fb(mut, live=board, by='board_check')
    return {'cards': cards, 'item': 'resume:' + CHECK_RESUME + ':zh'}


PRE['custom_profile_reminder_cases'] = custom_profile_reminder_cases
CHECKS.append((
    '客製履歷另開平台履歷才提醒,且不擋收下',
    """
      var bad=[], cases=P.cards||[], reminder='agent 會在平台上另外開一份履歷。';
      document.querySelector('[data-tab="ready"]').click();
      await T.resync();
      [...document.querySelectorAll('#app .cohead')].forEach(function(h){
        if(!h.parentNode.open)h.click();
      });
      await T.idle();
      var state=await T.state();
      cases.forEach(function(c){
        var card=T.card(c.id);
        if(!card){bad.push('找不到提醒案例卡 '+c.id+';DOM='+
          [...document.querySelectorAll('#app article[data-fid]')].map(function(x){return x.getAttribute('data-fid');}).join(','));return;}
        var accept=card.querySelector('[data-cust-action="accept"][data-cust-item="'+P.item+'"]');
        var row=accept&&accept.closest('.cust-doc');
        if(!row){bad.push('客製履歷那格沒有收下按鈕:'+
          JSON.stringify(state[c.id]||{}));return;}
        var shown=row.textContent.indexOf(reminder)>=0;
        if(shown!==c.reminder)bad.push((c.reminder?'缺少':'不該出現')+'另開履歷提醒');
        if(accept.disabled)bad.push('提醒擋住客製履歷收下');
      });
      // 看原檔與客製版差異:打開差異視窗
      if(cases.length){T.press('[data-cust-diff][data-cust-url="'+cases[0].id+'"]'); await T.idle();
        if(!await T.until(function(){var m=document.querySelector('#rzmodal .custom-diff-box'); return m&&/客製加的一行/.test(m.textContent);},5000))
          bad.push('按了看差異沒打開原檔與客製版的差異('+T.snack()+')');
        // 兩邊各自放大看,再回到對照:文字差異的開合留著、焦點回剛才那顆放大鈕
        var raw=document.querySelector('#rzmodal .custom-compare-text');
        if(!raw||raw.open)bad.push('文字差異沒有預設收著');
        if(raw){T.press('#rzmodal .custom-compare-text summary');if(!raw.open)bad.push('文字差異不能展開');}
        T.press('#rzmodal [data-cust-diff-zoom="custom"]');
        var frame=document.querySelector('#rzmodal iframe.rzm-pdf');
        if(!frame||!(frame.getAttribute('src')||'').startsWith('/api/file?path='))bad.push('放大客製檔案沒有開實際的檔案');
        T.press('#rzmodal [data-cust-diff-back]');
        var returned=document.querySelector('#rzmodal [data-cust-diff-zoom="custom"]'), txt=document.querySelector('#rzmodal .custom-compare-text');
        if(!returned||document.activeElement!==returned||!txt||!txt.open)bad.push('回到對照沒留住文字差異的開合,或焦點沒回放大鈕');
        var original=document.querySelector('#rzmodal [data-cust-diff-zoom="source"]');
        if(original&&!original.disabled){T.press('#rzmodal [data-cust-diff-zoom="source"]');
          var image=document.querySelector('#rzmodal .custom-compare-full .custom-compare-image');
          if(!image||!(image.getAttribute('src')||'').startsWith('/api/source-preview?'))bad.push('放大原檔沒有用原檔的排版預覽');
          T.press('#rzmodal [data-cust-diff-back]');}
        var x=document.querySelector('#rzmodal .rzm-x'); if(x)x.click();}
      return bad.join('；');
    """,
    'custom_profile_reminder_cases',
))


def attachment_approval_issue_case(board):
    """在示範投遞卡上放一筆平台附件不符,驗核准鈕和點擊處理都會擋下。"""
    import board_doc as bd
    import re
    parsed = bd.load(board)
    jobs = parsed['data'].get('jobs') or []
    if len(jobs) < 9:
        raise ValueError('示範看板少於九張卡,無法驗投遞核准')
    job = jobs[8]
    target = str(job.get('target') or '')
    match = re.search(r'\*\*[^*]+? · ([^*]+)\*\*', target)
    company = match.group(1).strip() if match else '示範公司'
    issue = '固定平台履歷附件「求職信」內容不同（固定版被蓋掉）'
    delivery = {
        'method': 'platform_profile', 'profile_kind': 'custom',
        'profile_url': 'https://profiles.example.invalid/custom',
    }

    def mut(fb):
        entry = fb.setdefault(job['id'], {})
        entry['app'] = 'ship'
        entry['form'] = {'f': []}
        entry.pop('approve', None)
        entry['ds'] = 'stuck'
        entry['apply'] = {
            'stage': 'fill', 'issues': [issue], 'tab_id': '5',
            'delivery': delivery, 'session': 'board-check-e2e',
        }

    bd.set_fb(mut, live=board, by='board_check')
    return {'id': job['id'], 'company': company, 'issue': issue}


PRE['attachment_approval_issue_case'] = attachment_approval_issue_case
CHECKS.append((
    '平台附件不符時核准停用,舊按鈕點擊也拒絕',
    r"""
      var bad=[], tab=document.querySelector('[data-tab="ship"]');
      if(!tab)return '找不到可投遞分頁';
      tab.click(); await T.resync();
      var head=[...document.querySelectorAll('#app .cohead')].find(function(h){return h.textContent.includes(P.company);});
      if(!head)return '找不到 '+P.company+' 的代投卡';
      if(!head.parentNode.open)head.click(); await T.idle();
      var card=T.card(P.id); if(!card)return '找不到 '+P.id+' 的代投卡';
      if(!card.textContent.includes(P.issue))bad.push('卡片沒有寫清楚附件名稱和內容不符');
      var approve=card.querySelector('[data-approve]');
      if(!approve)bad.push('卡片沒有顯示核准按鈕');
      else{
        if(!approve.disabled)bad.push('附件不符時核准按鈕仍可按');
        if(parseFloat(getComputedStyle(approve).opacity)>=0.9)bad.push('停用核准按鈕看起來仍可按');
        approve.disabled=false; approve.click(); await T.idle();
        var state=await T.state();
        if((state[P.id]||{}).approve)bad.push('點擊處理仍寫入核准');
        if(!(T.snack()||'').includes('還不能確認送出'))bad.push('點擊處理沒有說明確認送出被擋');
      }
      return bad.join('；');
    """,
    'attachment_approval_issue_case',
))

PRE['no_setup'] = lambda _board: None


def review_cards(board):
    """「一張一張看」要至少三張沒表態的卡。以前靠前面「找新職缺」那條在副本加的兩張假職缺,
    單跑或快版跳過那條就只剩一張,檢查一定失敗。自己補,不靠別條的順序。"""
    import board_doc as bd, time as _t
    d=bd.load(board); fb=json.loads(d['fb'])
    have=[j for j in d['data']['jobs'] if not fb.get(j['id']) and not j.get('bk')]
    need=max(0,4-len(have))
    if need:
        today=_t.strftime('%Y-%m-%d')
        new=[{'id':f'https://example.test/review/{int(_t.time())}-{i}','cat':'其他',
              'target':f'(檢查用)一張一張看 {i} · 檢查公司','chan':'官方','ammo':'','note':'',
              'bk':False,'dead':False,'added':today,'sum':{'fit':'檢查用'}} for i in range(need)]
        bd.set_data(lambda data,_fb: data['jobs'].extend(new), live=board)
    d=bd.load(board); fb=json.loads(d['fb'])
    prep_id=next(j['id'] for j in d['data']['jobs'] if not fb.get(j['id']) and not j.get('bk'))
    return {'added':need,'prep_id':prep_id}
PRE['review_cards'] = review_cards

CHECKS.append((
    '一張一張看:一次一張、表態存得進去而且自動換下一張,← 回得去看得到剛標的,→ 跳過,結束回到清單',
    r"""
      var bad=[], card=function(){return document.querySelector('#app .rv-card article[data-fid]');};
      if(P)await T.resync();
      document.querySelector('[data-tab="none"]').click(); await T.idle();
      var go=document.querySelector('[data-rvstart]'); if(!go)return '待評估那頁沒有「一張一張看」';
      go.click(); await T.idle();
      var c1=card(); if(!c1)return '按了之後沒有出現卡片';
      if(document.querySelectorAll('#app article[data-fid]').length!==1)bad.push('一次不只一張');
      if(document.getElementById('tabs').offsetHeight>0)bad.push('分頁列沒有收起來(專注模式只該剩這一張)');
      var fb=c1.querySelector('.fb-btns').getBoundingClientRect();
      if(fb.bottom>innerHeight+1)bad.push('表態鈕不在畫面裡(要黏在畫面底下)');
      // 上一張、跳過跟表態鈕一起在底下黏著那段(拇指搆得到);頂端那條不黏,不會蓋住公司名
      var nav=c1.querySelector('.card>.fb [data-rvgo="1"]');
      if(!nav)bad.push('跳過鈕不在底下黏著那一段');
      else{var nr=nav.getBoundingClientRect();
        if(nr.bottom>innerHeight+1)bad.push('跳過鈕不在畫面裡');
        if(matchMedia('(max-width:720px)').matches&&nr.height<44)bad.push('手機跳過鈕不到 44px');}
      if(getComputedStyle(document.querySelector('#app .rv-top')).position==='sticky')bad.push('頂端那條還黏著(會蓋住公司名)');
      var fid=c1.getAttribute('data-fid'), s0=((await T.state())[fid]||{}).s||'';
      var want=s0==='grow'?'meh':'grow';
      c1.querySelector('.fb-b[data-s="'+want+'"]').click(); await T.idle();
      await T.until(function(){var c=card(); return c&&c.getAttribute('data-fid')!==fid;},4000);
      if((((await T.state())[fid]||{}).s||'')!==want)bad.push('表態沒存進去');
      if(matchMedia('(max-width:720px)').matches){
        var toast=document.querySelector('#snack.on'), navNow=document.querySelector('#app .rv-card .rv-navrow');
        if(toast&&navNow&&!await T.until(function(){return toast.getBoundingClientRect().bottom<=navNow.getBoundingClientRect().top+1;},1000))
          bad.push('訊息條壓到上一張／跳過');}
      var c2=card(); if(!c2||c2.getAttribute('data-fid')===fid)bad.push('標完沒有換下一張('+((document.querySelector('#app .rv-pos')||{}).textContent||'')+')');
      var fid2=c2&&c2.getAttribute('data-fid');
      // 標完才想補原因:上面那一條「剛才 ✍️ 補原因」點了回到剛才那張
      var chip=document.querySelector('#app [data-rvlast]');
      if(!chip)bad.push('標完沒有「剛才 ✍️ 補原因」那一條');
      else{chip.click(); await T.idle();
        if(!card()||card().getAttribute('data-fid')!==fid)bad.push('點「補原因」沒回到剛才那張');
        document.querySelector('#app [data-rvgo="1"]').click(); await T.idle();}
      document.querySelector('#app [data-rvgo="-1"]').click(); await T.idle();
      var c3=card();
      if(!c3||c3.getAttribute('data-fid')!==fid)bad.push('按 ← 沒回到剛才那張');
      else if(!c3.querySelector('.fb-b.on[data-s="'+want+'"]'))bad.push('回到剛才那張,看不出標了什麼');
      document.dispatchEvent(new KeyboardEvent('keydown',{key:'ArrowRight',bubbles:true})); await T.idle();
      if(((card()||{getAttribute:function(){return '';}}).getAttribute('data-fid'))!==fid2)bad.push('→ 鍵沒有換到下一張');
      // 還原:回到那張再按一次同一顆(再按一次就是取消),待評估的卡原本沒有表態
      document.querySelector('#app [data-rvgo="-1"]').click(); await T.idle();
      var c4=card(); if(c4&&c4.getAttribute('data-fid')===fid&&!s0){c4.querySelector('.fb-b[data-s="'+want+'"]').click(); await T.idle(); await T.idle();}
      document.querySelector('#app [data-rvexit]').click(); await T.idle();
      if(document.querySelector('#app .rv'))bad.push('按結束沒回到清單');
      if(!document.querySelector('#app .cohead'))bad.push('結束後清單不見了');
      if(document.getElementById('tabs').offsetHeight===0)bad.push('結束後分頁列沒回來');
      if(!s0&&(((await T.state())[fid]||{}).s||''))bad.push('再按一次同一顆沒有取消表態');
      if(P&&P.prep_id){
        // 準備履歷那頁沒有讀卡模式;卡是在讀卡途中被送去準備履歷的(例如按喜歡順手加入準備),再改成普通／不喜歡要走離開流程
        document.querySelector('#tabs [data-tab="none"]').click(); await T.idle();
        var prepBefore=(await T.state())[P.prep_id]||{}, start=document.querySelector('#pagehd [data-rvstart]');
        if(!start)bad.push('新職缺沒有「一張一張看」');
        else{
          start.click(); await T.idle();
          var leaveCard=card(), hops=0;
          while(leaveCard&&leaveCard.getAttribute('data-fid')!==P.prep_id&&hops++<400){
            var next=document.querySelector('#app [data-rvgo="1"]'); if(!next||next.disabled)break;
            next.click(); await T.frame(); leaveCard=card();}
          if(!leaveCard||leaveCard.getAttribute('data-fid')!==P.prep_id)bad.push('讀卡模式找不到檢查卡');
          else{
            await T.put(P.prep_id,Object.assign({},prepBefore,{app:'prep'})); await T.resync();
            if((((await T.state())[P.prep_id])||{}).app!=='prep')bad.push('檢查卡沒有在準備履歷中');
            if(!card()||card().getAttribute('data-fid')!==P.prep_id)bad.push('跟伺服器對過之後讀卡沒停在檢查卡');
            var leaveMoods=[['dislike','不喜歡','不想要這種缺'],['meh','普通','還好,沒有想投']];
            for(var mi=0;mi<leaveMoods.length;mi++){
              var mood=leaveMoods[mi], button=document.querySelector('#app .rv-card .fb-b[data-s="'+mood[0]+'"]');
              if(!button){bad.push('讀卡中的準備卡沒有「'+mood[1]+'」');break;}
              var oldSnack=document.getElementById('snack'); if(oldSnack)oldSnack.className='';
              button.click();
              var expectedTitle='已標「'+mood[1]+'」，換下一張';
              var toast=await T.until(function(){var e=document.querySelector('#snack.on'), t=e&&e.querySelector('.snack-t b');
                return e&&e.querySelector('.snack-undo')&&t&&t.textContent===expectedTitle?e:null;},8000);
              if(!toast){bad.push('標「'+mood[1]+'」沒有復原訊息');break;}
              await T.idle(); if((((await T.state())[P.prep_id])||{}).app)bad.push('標「'+mood[1]+'」沒有退出流程');
              if((toast.querySelector('.snack-t b')||{}).textContent!==expectedTitle)bad.push('標「'+mood[1]+'」訊息標題不一致');
              if((toast.querySelector('.snack-sub')||{}).textContent!==mood[2])bad.push('標「'+mood[1]+'」沒有一般表態提示');
              toast.querySelector('.snack-undo').click(); await T.idle();
              if(!card()||card().getAttribute('data-fid')!==P.prep_id)bad.push('讀卡復原沒有回到原卡');
              var returned=(await T.state())[P.prep_id]||{};
              if(returned.app!=='prep'||returned.s)bad.push('讀卡復原沒有還原準備階段與表態');
              var review=JSON.parse(localStorage.getItem('sts_review')||'{}');
              if(review.marked!==0)bad.push('讀卡復原沒有扣回表態計數');
            }
          }
          var exit=document.querySelector('#app [data-rvexit]'); if(exit){exit.click(); await T.idle();}
        }
        await T.put(P.prep_id,prepBefore); await T.resync();
      }
      return bad.join('；');
    """,
    'review_cards', {'viewports': ['desktop', 'mobile']},
))


CHECKS.append((
    '手機寬度每一頁都不會左右捲(卡片裡一段不換行的字不能把整欄撐寬)',
    r"""
      var bad=[], tabs=['none','prep','ready','ship','sent','iv','rm','cfg'];
      for(var i=0;i<tabs.length;i++){
        var t=document.querySelector('[data-tab="'+tabs[i]+'"]'); if(!t)throw new Error('找不到分頁');
        t.click(); await T.idle();
        [].slice.call(document.querySelectorAll('#app .cogrp')).slice(0,4).forEach(function(d){if(!d.open)d.querySelector('summary').click();});
        await T.idle();
        // 示範資料的檔名都很短;塞一個真實長度、不換行的附件名,驗的是版面擋不擋得住
        // (示範卡沒有履歷,照真卡的結構在第一張卡上補一列附件)
        var c0=document.querySelector('#app article[data-fid]');
        if(c0){var r=document.createElement('div'); r.className='vd-ship';
          var pill='<span class="att-pill"><span class="att-n">Sandbox Attachment With A Deliberately Long Unbroken Title For Layout Testing Only</span></span>';
          r.innerHTML='<button class="rz-open ship-rz" type="button">English·測試</button><span class="ship-att"><span class="ship-att-k">附件 2 份</span>'+pill+pill+'</span>';
          var v=document.createElement('div'); v.className='vd y'; v.appendChild(r); c0.appendChild(v);}
        // 手機模擬下內容一撐寬,瀏覽器會把整頁縮小塞進去(innerWidth 跟著變大),要拿螢幕寬比
        var w=document.documentElement.scrollWidth, sw=screen.width;
        if(w>sw+1)bad.push(tabs[i]+' 寬 '+w+'px(螢幕 '+sw+')');
        [].slice.call(document.querySelectorAll('#app .cogrp[open]')).forEach(function(d){d.querySelector('summary').click();});
      }
      document.querySelector('[data-tab="none"]').click(); await T.idle();
      return bad.join('；');
    """,
    'no_setup', {'viewports': ['mobile']},
))


CHECKS.append((
    '導覽:桌機側欄三組全看得到;手機頂端只放目前那一組、底部三組導覽換組回到那組上次停的分頁;外觀淺色/深色/跟系統切得過去也記得住',
    r"""
      var bad=[], mob=matchMedia('(max-width:720px)').matches, root=document.documentElement;
      function shown(sel){var e=document.querySelector(sel); return !!(e&&e.getBoundingClientRect().height);}
      var g=[].map.call(document.querySelectorAll('#tabs .tabgrp'),function(x){return x.getAttribute('aria-label');}).join('、');
      if(g!=='找工作、投遞流程、出錯與設定')bad.push('分頁的分組是「'+g+'」');
      if(mob){
        if(!shown('#tabs .botnav'))bad.push('手機底部沒有三組導覽');
        document.querySelector('#tabs [data-tab="none"]').click(); await T.idle();   // 看板記得上次停的分頁:從找工作那組出發
        if(shown('#tabs [data-tab="ready"]'))bad.push('在找工作那組時,頂端還看得到投遞流程的分頁');
        document.querySelector('#tabs [data-tab="like"]').click(); await T.idle();
        var flowButton=document.querySelector('#tabs [data-botgrp="flow"]'); flowButton.focus(); flowButton.click(); await T.idle();
        var focusedFlow=document.querySelector('#tabs [data-botgrp="flow"]');
        if(document.activeElement!==focusedFlow)bad.push('換組重畫後焦點沒有回到新的投遞流程按鈕');
        var on=(document.querySelector('#tabs .tab.on')||{}).getAttribute&&document.querySelector('#tabs .tab.on').getAttribute('data-tab');
        if(['prep','ready','ship','sent','iv'].indexOf(on)<0)bad.push('按了底部「投遞流程」沒換到那一組');
        if(!shown('#tabs [data-tab="ready"]'))bad.push('換到投遞流程後頂端看不到那一組的分頁');
        document.querySelector('#tabs [data-tab="ship"]').click(); await T.idle();
        T.press('#tabs [data-botgrp="find"]'); await T.idle();
        if(!document.querySelector('#tabs .tab.on[data-tab="like"]'))bad.push('按回底部「找工作」沒回到上次停的「喜歡」');
        T.press('#tabs [data-botgrp="flow"]'); await T.idle();
        if(!document.querySelector('#tabs .tab.on[data-tab="ship"]'))bad.push('按回底部「投遞流程」沒回到上次停的「可以投了」');
        if(document.documentElement.scrollWidth>innerWidth+1)bad.push('手機導覽讓頁面橫捲');
      }else{
        if(shown('#tabs .botnav'))bad.push('桌機看得到手機的底部導覽');
        ['none','ready','techerr','cfg'].forEach(function(k){if(!shown('#tabs [data-tab="'+k+'"]'))bad.push('桌機側欄看不到「'+k+'」');});
        // 收起側欄:剩一條窄欄,每一頁和張數照樣看得到、點得到;頁頂多一顆展開鈕;展開回來
        if(shown('#hdr [data-sidetog]'))bad.push('側欄展開著,頁頂還有展開鈕');
        T.press('#tabs [data-sidetog]'); await T.idle();
        var tw=document.getElementById('tabs').offsetWidth;
        if(tw>80)bad.push('按了收起側欄,側欄還有 '+tw+' 寬');
        [].forEach.call(document.querySelectorAll('#tabs .tab'),function(t){var k=t.getAttribute('data-tab');
          if(!shown('#tabs [data-tab="'+k+'"]'))bad.push('收起側欄後看不到「'+k+'」那一頁');
          else if(k!=='cfg'&&!(t.querySelector('.n')||{}).offsetWidth)bad.push('收起側欄後「'+k+'」看不到張數');});
        var hb=document.querySelector('#hdr [data-sidetog]');
        if(!shown('#hdr [data-sidetog]')||hb.getAttribute('aria-expanded')!=='false')bad.push('收起側欄後頁頂沒有展開鈕');
        T.press('#hdr [data-sidetog]'); await T.idle();
        if(document.getElementById('tabs').offsetWidth<200)bad.push('按了展開側欄沒展開回來');
        try{localStorage.removeItem('jobsalvo.side');}catch(e){}
      }
      var at='#hdr ', sys=matchMedia('(prefers-color-scheme: dark)').matches?'dark':'light';
      // 外觀收成頁首一顆圖示鈕(桌機手機一樣):一進來三選一是收著的,按了才打開
      {var tp=document.querySelector('#hdr .theme-pop');
        if(!tp||!tp.hidden)bad.push('桌機頁首的外觀三選一一進來就攤開');
        T.press('#hdr [data-themeopen]'); await T.frame();
        if(!tp||tp.hidden||!tp.getBoundingClientRect().height)bad.push('按了外觀那顆沒打開三選一');}
      try{
        T.press(at+'[data-themeset="dark"]'); await T.frame();
        if(root.getAttribute('data-theme')!=='dark'||getComputedStyle(document.body).backgroundColor!=='rgb(17, 17, 16)')bad.push('按「深色」畫面沒變深');
        var keep=''; try{keep=localStorage.getItem('jobsalvo.theme');}catch(e){}
        if(keep!=='dark')bad.push('「深色」沒記在這個瀏覽器');
        T.press(at+'[data-themeset="light"]'); await T.frame();
        if(root.getAttribute('data-theme')!=='light'||getComputedStyle(document.body).backgroundColor!=='rgb(246, 246, 244)')bad.push('按「淺色」畫面沒變淺');
        T.press(at+'[data-themeset="system"]'); await T.frame();
        if(root.getAttribute('data-theme')!==sys)bad.push('按「跟系統」沒照系統的外觀');
        if((document.querySelector(at+'[data-themeset="system"]')||{}).getAttribute('aria-pressed')!=='true')bad.push('選中的那顆沒標 aria-pressed');
      }finally{try{localStorage.removeItem('jobsalvo.theme');}catch(e){}}
      try{localStorage.removeItem('jobsalvo.lasttab');}catch(e){}
      document.querySelector('#tabs [data-tab="none"]').click(); await T.idle();
      return bad.join('；');
    """,
    'no_setup', {'viewports': ['mobile', 'wide'], 'fresh_page': True},
))


CHECKS.append((
    '手機篩選收成一顆「篩選 · 排序」:一進來收著,按了攤成直式清單、不橫捲;改了條件鈕上寫幾個;公司列的計數寫字',
    r"""
      var bad=[];
      document.querySelector('[data-tab="all"]').click(); await T.idle();
      var bar=document.querySelector('#app .ctl-main');
      if(!bar)return '找不到篩選那一排';
      var touchFold=document.querySelector('#app [data-ctlfold]');
      if(touchFold&&touchFold.getBoundingClientRect().height<44)bad.push('手機「篩選 · 排序」不到 44px');
      if(bar.getBoundingClientRect().height>0)bad.push('手機一進來篩選那一排就攤開(要收成一顆)');
      T.press('#app [data-ctlfold]'); await T.frame();
      bar=document.querySelector('#app .ctl-main');
      var ctls=[].slice.call(bar.querySelectorAll('[data-ctl]'));
      if(ctls.length<4)bad.push('打開後篩選只有 '+ctls.length+' 個');
      if(ctls.some(function(c){var r=c.getBoundingClientRect(); return !r.height||r.right>innerWidth+1||r.left<-1;}))bad.push('打開後有篩選在畫面外');
      if(bar.scrollWidth>bar.clientWidth+1)bad.push('打開後還是要橫捲');
      // 改一個條件:收著的鈕上寫 1;改回來
      var rg=bar.querySelector('[data-ctl="range"]'); rg.click(); await T.idle();
      var opt=[].slice.call(document.querySelectorAll('#ctlmenu .ctlopt')).filter(function(o){return o.getAttribute('data-val')!=='0';})[0];
      if(!opt)bad.push('進板選單沒有選項');
      else{opt.click(); await T.idle();
        var fb=document.querySelector('#app [data-ctlfold]');
        if(!fb||!/1/.test((fb.querySelector('b')||{}).textContent||''))bad.push('改了一個條件,「篩選 · 排序」上沒寫 1');
        document.querySelector('#app [data-ctl="range"]').click(); await T.idle();
        document.querySelector('#ctlmenu .ctlopt[data-val="0"]').click(); await T.idle();}
      // 公司列的計數:手機上圖示後面有字(沒有滑鼠提示)
      var dot=document.querySelector('#app .codot');
      if(dot&&!((dot.querySelector('.codot-w')||{}).offsetWidth))bad.push('手機公司列的計數只有圖示沒有字');
      var fb2=document.querySelector('#app [data-ctlfold]'); if(fb2&&fb2.getAttribute('aria-expanded')==='true')fb2.click();
      document.querySelector('[data-tab="none"]').click(); await T.idle();
      return bad.join('；');
    """,
    'no_setup', {'viewports': ['mobile'], 'fresh_page': True},
))


CHECKS.append((
    '手機公司列:整家都是近 7 天進的,只有一張才不寫「近 7 天 N 張」(旁邊的進板時間就是它);兩張以上要留(時間只是最新那張)',
    r"""
      var bad=[], multi=0, one=0;
      document.querySelector('[data-tab="all"]').click(); await T.idle();
      [].forEach.call(document.querySelectorAll('#app .cohead'),function(h){
        var nw=h.querySelector('.conew'), con=h.querySelector('.con'); if(!nw||!con)return;
        var n=+con.textContent, k=+nw.lastChild.textContent.replace(/\D/g,''), nm=(h.querySelector('.coname')||{}).textContent;
        if(k!==n)return;   // 不是整家都近 7 天進的:一律寫
        if(n>=2){multi++; if(!nw.offsetWidth)bad.push('「'+nm+'」'+n+' 張全是近 7 天進的,「近 7 天 '+n+' 張」被拿掉了(旁邊的時間只是最新那張)');}
        else{one++; if(nw.offsetWidth)bad.push('「'+nm+'」只有一張,「近 7 天 1 張」跟旁邊的進板時間重複,還寫著');}});
      if(!multi)bad.push('示範資料裡沒有「兩張以上、全是近 7 天進的」那一家,測不出來');
      if(!one)bad.push('示範資料裡沒有「只有一張、近 7 天進的」那一家,測不出來');
      document.querySelector('[data-tab="none"]').click(); await T.idle();
      return bad.join('；');
    """,
    'no_setup', {'viewports': ['mobile'], 'fresh_page': True},
))


CHECKS.append((
    '設定頁「你的履歷」收著時寫每一份履歷的名稱,平台履歷寫實際狀態:回報裡同步交接給你的那一份算卡住,那一份旁邊「看回報」打開那一則',
    r"""
      // 回報記著卡住的是哪一份(agent_report.settle 的 parts)就對到那一份;示範資料沒登記平台履歷時,對不上的卡住也要單獨列出來
      var bad=[], cf=await fetch('/api/settings').then(function(r){return r.json();}), ps=(cf.profile_status||[])[0]||{platform:'示範平台',lang:'zh',variant:'board-check'};
      var keep=(await T.state()).__inbox__||[], parts={};
      parts['sync:'+ps.platform+'/'+ps.lang+'/'+ps.variant]={line:'測試:要登入 '+Date.now(),job:'',url:'https://example.com/login'};
      await T.put('__inbox__',[{id:'rzs1',at:'2026-01-01T09:00:00',from:'平台履歷同步',key:'handoff:example.com',parts:parts,
        msg:'example.com 要你本人處理：\n測試:要登入',need:'在該頁完成登入',n:1,url:'https://example.com/login'}]);
      await T.resync();
      document.querySelector('[data-tab="cfg"]').click();
      await T.until(function(){return document.querySelector('#app details[data-fold="cfg:resumes"]');},8000);
      var d=document.querySelector('#app details[data-fold="cfg:resumes"]'), sm=d.querySelector('summary').textContent;
      (((cf.effective||{}).resume||{}).resumes||[]).forEach(function(r){if(sm.indexOf(r.name||r.id)<0)bad.push('你的履歷收著沒寫「'+(r.name||r.id)+'」');});
      if(!/份卡住|1 件同步回報要你處理/.test(sm))bad.push('你的履歷收著沒寫平台履歷卡住:'+sm.trim().slice(0,80));
      if(!d.open)d.querySelector('summary').click(); await T.idle();
      if(!document.querySelector('#app [data-openinbox="rzs1"]'))bad.push('卡住的那一份旁邊沒有「看回報」');
      else{T.press('#app [data-openinbox="rzs1"]'); await T.idle();
        var r=document.querySelector('#inboxbar [data-ib="rzs1"]'), ib=document.querySelector('#inboxbar details.inbox-d');
        if(!r||!ib||!ib.open||(r.tagName==='DETAILS'&&!r.open))bad.push('按「看回報」沒有打開那一則回報');}
      await T.put('__inbox__',keep); await T.resync();
      document.querySelector('[data-tab="none"]').click(); await T.idle();
      return bad.join('；');
    """,
    'no_setup', {'viewports': ['wide'], 'fresh_page': True},
))


def own_hint_case(board):
    """五張可投遞卡:X 有欄位且答案已確認,Y 有一欄用到待確認答案(zz_hint),
    Z 有 0 欄紀錄、W 沒有表單紀錄,V 同 Y 但填好的那一頁不見了(gone);
    U 答案都確認過、也已確認送出(「送出已確認的」會送的那種卡)。"""
    import board_doc as bd
    import form_record as fr
    jobs = [j for j in bd.load(board)['data']['jobs'] if not j.get('bk')]
    x, y, z, w, v, u = (j['id'] for j in jobs[7:13])

    def mut(fb):
        form = lambda k: {'plat': '測試', 'at': '2026-01-01', 'f': [{'q': k + '?', 'src': 'bank', 'k': k}]}
        fb[x] = {'app': 'ship', 'form': form('zz_confirmed')}
        fb[y] = {'app': 'ship', 'form': form('zz_hint')}
        fb[z] = {'app': 'ship', 'form': {'plat': '測試', 'at': '2026-01-01', 'f': []}}
        fb[w] = {'app': 'ship'}
        fb[v] = {'app': 'ship', 'ds': 'gone', 'form': form('zz_hint'), 'apply': {'issues': ['填好的那一頁不見了,要重填']}}
        fb['__ans__'] = [e for e in fb.get('__ans__') or [] if e.get('k') not in ('zz_hint', 'zz_confirmed')] + [
            {'k': 'zz_confirmed', 'q': '已確認測試', 'v': 'Ready', 'zh': '完成', 'at': '2026-01-01'},
            {'k': 'zz_hint', 'q': '提示測試', 'v': 'Yes', 'zh': '是', 'why': '測試用的推論', 'inf': '2026-01-01'}]
        fb[u] = {'app': 'ship', 'ds': 'confirmed', 'form': form('zz_confirmed'),
                 'apply': {'stage': 'fill', 'issues': [], 'session': 'board-check-live', 'tab_id': '12345',
                           'delivery': {'method': 'direct_upload'}, 'at': '2026-01-01T00:00:00'}}
        fb[u]['approve'] = fr.approval(fb, u, '2026-01-01T00:01:00')
    bd.set_fb(mut, live=board, by='board_check')
    return {'x': x, 'y': y, 'z': z, 'w': w, 'v': v, 'u': u}


PRE['own_hint_case'] = own_hint_case
CHECKS.append((
    '可投遞卡:有待確認答案時填表鈕照常是主要;提示只在這張表單用到時出現,寫「送出前」',
    r"""
      var bad=[]; document.querySelector('[data-tab="ship"]').click(); await T.resync();
      [].slice.call(document.querySelectorAll('#app .cogrp')).forEach(function(d){if(!d.open)d.querySelector('summary').click();});
      await T.idle();
      var X=T.card(P.x), Y=T.card(P.y), Z=T.card(P.z), W=T.card(P.w), V=T.card(P.v); if(!X||!Y||!Z||!W||!V)return '找不到種下去的五張卡';
      function fill(c){return c.querySelector('.ap-acts [data-runone^="apply|"]');}
      function primary(c){var b=fill(c); return !!b&&b.classList.contains('ap-main')&&b.classList.contains('adv');}
      function hint(c){var h=c.querySelector('.ap-hint'); return h?h.textContent:'';}
      if(!/1 條答案等你確認/.test((Y.querySelector('.fm-line')||{}).textContent||''))bad.push('種下去的待確認答案沒出現在 Y 卡上');
      // 整頁有待確認的答案時,每一張的填表鈕都照原本的主次(填表不會停在那一題,擋的是確認送出)
      [['X',X],['Y',Y],['Z',Z],['W',W]].forEach(function(p){if(!primary(p[1]))bad.push(p[0]+' 卡的「讓 agent 填這張」不是主要按鈕');});
      if(!/送出前要先確認 1 條答案/.test(hint(Y)))bad.push('Y 用到 1 條待確認答案,提示沒寫「送出前要先確認 1 條答案」,是「'+hint(Y)+'」');
      if(/填起來才不會停/.test(hint(Y)))bad.push('提示還說填表會停在待確認的答案');
      [['X',X],['Z',Z],['W',W]].forEach(function(p){if(hint(p[1]))bad.push(p[0]+' 卡用不到(或還不知道用到)待確認答案,卻寫了提示:'+hint(p[1]));});
      var zline=(Z.querySelector('.fm-line')||{}).textContent||'';
      if(!/0 欄/.test(zline)||!/沒有欄位紀錄/.test(zline)||/答案都確認過了|尚未/.test(zline))bad.push('0 欄表單的字不是不假設原因的「沒有欄位紀錄」(0 欄也可能是一鍵應徵),是「'+zline+'」');
      // 填好的頁不見了、又有待確認答案:不能沒有重填入口
      if(!fill(V))bad.push('V 頁不見了又有待確認答案,卡上沒有重填入口');
      return bad.join('；');
    """,
    'own_hint_case', {'fresh_page': True},
))
CHECKS.append((
    '可投遞那一頁最上面:有待確認答案時「讓 agent 填表單」「送出已確認的」照常是主要按鈕;說明寫送出前要先確認幾條',
    r"""
      var bad=[]; document.querySelector('[data-tab="ship"]').click(); await T.resync(); await T.idle();
      var bar=document.getElementById('applybar'); if(!bar)return '可投遞那一頁最上面沒有填表那一列';
      if(!document.querySelector('#app .ansq-go'))return '種下去的待確認答案沒讓頁面出現「一條一條確認答案」';
      var f=bar.querySelector('[data-applyrun="fill"]'), s=bar.querySelector('[data-applyrun="submit"]');
      if(!f)bad.push('整批沒有「讓 agent 填表單」');
      else if(!f.classList.contains('adv'))bad.push('有待確認答案時整批「讓 agent 填表單」被降成次要(填表不會停在待確認的答案)');
      if(!s)bad.push('已確認送出、答案都確認過的卡,最上面沒有「送出已確認的」');
      else if(!s.classList.contains('adv'))bad.push('「送出已確認的」只送答案都確認過的卡,待確認答案擋不到它,卻被降成次要');
      var h=(bar.querySelector('.ap-hint')||{}).textContent||'';
      if(!/送出前要先確認 1 條答案/.test(h))bad.push('整批填表的說明沒寫「送出前要先確認 1 條答案」,是「'+h+'」');
      return bad.join('；');
    """,
    'own_hint_case', {'fresh_page': True},
))
def zero_field_ask_case(board):
    """一張 0 欄、用平台履歷的卡(一鍵應徵那種):表單沒問題目,可是那份平台履歷的專用答案有一條待確認。"""
    import board_doc as bd
    url = 'https://profiles.example.invalid/custom'
    job = [j for j in bd.load(board)['data']['jobs'] if not j.get('bk')][7]['id']

    def mut(fb):
        fb[job] = {'app': 'ship', 'form': {'plat': '測試', 'at': '2026-01-01', 'f': []},
                   'apply': {'delivery': {'method': 'platform_profile', 'profile_url': url}}}
        fb['__ans__'] = [e for e in fb.get('__ans__') or [] if e.get('k') != 'zz_plat'] + [
            {'k': 'zz_plat', 'q': '平台答案測試', 'v': 'Yes', 'zh': '是', 'why': '測試用的推論', 'inf': '2026-01-01',
             'profile_url': url}]
    bd.set_fb(mut, live=board, by='board_check')
    return {'id': job}


PRE['zero_field_ask_case'] = zero_field_ask_case
CHECKS.append((
    '可投遞卡:0 欄、用平台履歷、那份履歷有待確認答案:卡上和整批那一列照樣寫送出前要先確認 1 條答案',
    r"""
      var bad=[]; document.querySelector('[data-tab="ship"]').click(); await T.resync();
      [].slice.call(document.querySelectorAll('#app .cogrp')).forEach(function(d){if(!d.open)d.querySelector('summary').click();});
      await T.idle();
      var c=T.card(P.id); if(!c)return '找不到種下去的卡';
      var line=(c.querySelector('.fm-line')||{}).textContent||'';
      if(!/0 欄/.test(line)||!/1 條答案等你確認/.test(line))bad.push('前提不成立:0 欄那一行沒寫 1 條答案等你確認,是「'+line+'」');
      var h=(c.querySelector('.ap-hint')||{}).textContent||'';
      if(!/送出前要先確認 1 條答案/.test(h))bad.push('0 欄卡用到 1 條待確認答案,按鈕下面沒寫「送出前要先確認 1 條答案」,是「'+h+'」');
      var bh=((document.getElementById('applybar')||{}).querySelector?document.getElementById('applybar').querySelector('.ap-hint'):null);
      bh=bh?bh.textContent:'';
      if(!/送出前要先確認 1 條答案/.test(bh))bad.push('整批那一列沒把這張算進去,是「'+bh+'」');
      return bad.join('；');
    """,
    'zero_field_ask_case', {'fresh_page': True},
))
CHECKS.append((
    '設定頁平台履歷:手機上一份一列,名字和狀態同一行,無空格英文名在名稱欄內折行;桌機排法不變',
    r"""
      var bad=[], originalFetch=window.fetch;
      var longName='ExecutiveResumeNameWithNoSpacesAndAnUnusuallyLongEnglishIdentifierForMobileLayoutRegressionCheck'.repeat(2);
      var mk=function(variant,state,extra){return Object.assign({platform:'board-check.example',lang:'en',variant:variant,state:state},extra||{});};
      var states=[mk(longName,'ok',{confirmation_pending:true}),mk('short-name','master-changed')];
      // 短名那份上一輪沒同步過:原因另起一行寫在下面,不能把名字和狀態拆開
      var results=[{platform:'board-check.example',lang:'en',variant:'short-name',ok:false,msg:'HTTP 503: sync failed'}];
      window.fetch=async function(input,init){
        var response=await originalFetch(input,init), url=String(input);
        if(url.indexOf('/api/settings')>=0&&(!init||!init.method||init.method==='GET')){
          var settings=await response.json(); settings.profile_status=states;
          return new Response(JSON.stringify(settings),{status:response.status,headers:{'content-type':'application/json'}});
        }
        if(url.indexOf('/api/rev')>=0){
          var revision=await response.json(); revision.sync=Object.assign({},revision.sync||{},{results:results});
          return new Response(JSON.stringify(revision),{status:response.status,headers:{'content-type':'application/json'}});
        }
        return response;
      };
      await T.resync();
      document.querySelector('[data-tab="none"]').click(); await T.idle();
      document.querySelector('[data-tab="cfg"]').click(); await T.idle();
      var rowFor=function(name){return Array.from(document.querySelectorAll('#app .cfg-row')).find(function(row){return row.textContent.indexOf(name)>=0;});};
      var d=document.querySelector('#app details[data-fold="cfg:resumes"]'); if(d&&!d.open)d.querySelector('summary').click();
      document.dispatchEvent(new Event('visibilitychange'));
      await T.until(function(){return rowFor('short-name');},8000);
      var longRow=rowFor(longName), shortRow=rowFor('short-name');
      var k=longRow.querySelector('.cfg-k'), f=longRow.querySelector('.cfg-file');
      var sk=shortRow.querySelector('.cfg-k'), sf=shortRow.querySelector('.cfg-file'), help=shortRow.querySelector('.cfg-help');
      if(matchMedia('(max-width:560px)').matches){
        if(f.getBoundingClientRect().top>=k.getBoundingClientRect().bottom-2)bad.push('名字長的時候狀態被擠到名字下面一行');   // 名字折兩行時狀態垂直置中,比的是有沒有落在名字下面
        if(k.scrollWidth>k.clientWidth+1)bad.push('無空格英文名字超出名稱欄');
        if(longRow.scrollWidth>longRow.clientWidth+1||longRow.getBoundingClientRect().right>window.innerWidth+1)bad.push('平台履歷那列溢出到狀態或畫面外');
        if(sf.getBoundingClientRect().top>=sk.getBoundingClientRect().bottom-2)bad.push('名字短的時候狀態也被擠到名字下面一行');
        if(!help||help.getBoundingClientRect().top<sf.getBoundingClientRect().bottom-2)bad.push('失敗原因沒有另起一行寫在名字和狀態下面');
      }else{
        // 桌機跟沒改之前一樣:沒有列間細線、狀態緊接在名字後面(不推到最右)、名稱欄不撐滿
        var rs=getComputedStyle(shortRow), fs=getComputedStyle(sf), ks=getComputedStyle(sk);
        if(rs.borderBottomWidth!=='0px')bad.push('桌機的平台履歷列多了細線');
        if(fs.marginLeft!=='0px')bad.push('桌機的狀態被推到最右邊');
        if(ks.flexGrow!=='0'||ks.minWidth!=='84px')bad.push('桌機的名稱欄排法變了');
      }
      window.fetch=originalFetch; await T.resync();
      document.querySelector('[data-tab="none"]').click(); await T.idle();
      return bad.join('；');
    """,
    'no_setup', {'viewports': ['mobile', 'wide'], 'fresh_page': True},
))


CHECKS.append((
    '設定頁平台履歷:狀態已同步的那份不看上一輪的失敗結果,還沒同步好的照舊寫原因',
    r"""
      var bad=[], originalFetch=window.fetch;
      var mk=function(variant,state){return {platform:'board-check.example',lang:'en',variant:variant,state:state};};
      var fail=function(variant){return {platform:'board-check.example',lang:'en',variant:variant,ok:false,msg:'HTTP 503: sync failed'};};
      // 上一輪全部同步兩份都沒過,之後第一份被別的流程同步成功(狀態 ok),第二份真的還沒好
      var states=[mk('synced-later','ok'),mk('still-failing','master-changed')];
      var results=[fail('synced-later'),fail('still-failing')];
      window.fetch=async function(input,init){
        var response=await originalFetch(input,init), url=String(input);
        if(url.indexOf('/api/settings')>=0&&(!init||!init.method||init.method==='GET')){
          var settings=await response.json(); settings.profile_status=states;
          return new Response(JSON.stringify(settings),{status:response.status,headers:{'content-type':'application/json'}});
        }
        if(url.indexOf('/api/rev')>=0){
          var revision=await response.json(); revision.sync=Object.assign({},revision.sync||{},{results:results});
          return new Response(JSON.stringify(revision),{status:response.status,headers:{'content-type':'application/json'}});
        }
        return response;
      };
      await T.resync();
      document.querySelector('[data-tab="none"]').click(); await T.idle();
      document.querySelector('[data-tab="cfg"]').click(); await T.idle();
      var d=document.querySelector('#app details[data-fold="cfg:resumes"]');
      document.dispatchEvent(new Event('visibilitychange'));
      await T.until(function(){return d.querySelector('summary').textContent.indexOf('份卡住')>=0;},8000);
      var sum=d.querySelector('summary').textContent;
      if(sum.indexOf('1 份卡住')<0||sum.indexOf('2 份卡住')>=0)bad.push('收起來的摘要把已同步的那份也算成卡住:'+sum.replace(/\s+/g,' ').slice(-60));
      if(!d.open)d.querySelector('summary').click();
      var rowFor=function(name){return Array.from(document.querySelectorAll('#app .cfg-row')).find(function(row){return row.textContent.indexOf(name)>=0;});};
      var okRow=rowFor('synced-later'), failRow=rowFor('still-failing');
      var text=function(row){var s=row&&row.querySelector('.cfg-file'); return s?s.textContent:'';};
      var cause=function(row){return row&&row.querySelector('.cfg-help');};
      if(text(okRow).indexOf('已跟上最新原稿')<0)bad.push('之後同步成功的那份,狀態格不是「已跟上最新原稿」');
      if(cause(okRow))bad.push('之後同步成功的那份,還掛著上一輪的「卡住」');
      if(text(failRow).indexOf('落後')<0)bad.push('還沒同步好的那份,狀態格不是「落後」');
      if(!cause(failRow)||cause(failRow).textContent.indexOf('卡住：HTTP 503: sync failed')<0)bad.push('還沒同步好的那份,下一行沒寫失敗原因');
      window.fetch=originalFetch; await T.resync();
      document.querySelector('[data-tab="none"]').click(); await T.idle();
      return bad.join('；');
    """,
    'no_setup', {'viewports': ['mobile'], 'fresh_page': True},
))


CHECKS.append((
    '設定頁自動流程:勾選框對齊字的第一行(手機上不整句掉到下一行),說明排在那一項下面、對齊字',
    r"""
      var bad=[];
      document.querySelector('[data-tab="cfg"]').click();
      await T.until(function(){return document.querySelector('#app details[data-fold="cfg:flow"]');},8000);
      var d=document.querySelector('#app details[data-fold="cfg:flow"]'); if(!d.open)d.querySelector('summary').click(); await T.idle();
      d.querySelectorAll('label.cfg-row input[data-cfcheck^="flow."]').forEach(function(c){
        var t=c.nextElementSibling; if(!t||!t.classList.contains('cfg-ck')){bad.push('勾選框後面的字沒包在 .cfg-ck');return;}
        var cr=c.getBoundingClientRect(), tr=t.getBoundingClientRect(), lh=parseFloat(getComputedStyle(t).lineHeight)||20, mid=(cr.top+cr.bottom)/2, nm=t.firstChild.textContent.slice(0,14);
        if(mid<tr.top||mid>tr.top+lh)bad.push('「'+nm+'」的勾選框沒對齊字的第一行');
        var x=t.querySelector('.cfg-file'); if(x){var xr=x.getBoundingClientRect();
          if(xr.top<tr.top+lh-2)bad.push('「'+nm+'」的說明沒排在下面');
          if(Math.abs(xr.left-tr.left)>2)bad.push('「'+nm+'」的說明沒對齊字');}});
      document.querySelector('[data-tab="none"]').click(); await T.idle();
      return bad.join('；');
    """,
    'no_setup', {'viewports': ['mobile', 'wide'], 'fresh_page': True},
))


CHECKS.append((
    '設定頁你的附件:一份一列(名字,下面一行狀態),點開才是整張;新增的那份直接打開',
    r'''
      var bad=[]; document.querySelector('[data-tab="cfg"]').click();
      await T.until(function(){return document.querySelector('#app details[data-fold="cfg:attachments"]');},8000);
      var d=document.querySelector('#app details[data-fold="cfg:attachments"]'); if(!d.open)d.querySelector('summary').click(); await T.idle();
      var nw=document.getElementById('cfg-anew'); nw.value='檢查用附件'; T.press('#app [data-cfattadd]'); await T.frame(); await T.frame();
      var rows=[].slice.call(document.querySelectorAll('#app details[data-fold="cfg:attachments"] details.cfg-att'));
      if(!rows.length)bad.push('附件沒有一份一列(details.cfg-att)');
      rows.forEach(function(a){
        var nm=a.querySelector(':scope>summary .att-nm'), st=a.querySelector(':scope>summary .att-st'), mine=nm&&nm.textContent==='檢查用附件';
        if(!nm||!st||!st.textContent.trim())bad.push('附件那一列沒有名字和狀態');
        if(mine&&!a.open)bad.push('新增的附件沒直接打開');
        if(mine&&st&&st.textContent.indexOf('還沒上傳')<0)bad.push('新增的附件狀態沒寫「還沒上傳」');
        if(!mine&&a.open)bad.push('其他附件一打開就整張攤開');
        var del=a.querySelector('[data-cfattdel]');
        if(del&&del.checkVisibility()!==a.open)bad.push('收起來的附件還看得到刪除鈕');});
      // 改名、取消附上:收起來那一列跟著改
      var mine=rows.filter(function(a){return a.open;})[0], inp=mine&&mine.querySelector('input[data-cf$=".name"]'), ck=mine&&mine.querySelector('input[data-cfcheck$=".enabled"]');
      if(inp&&ck){inp.value='檢查用附件改名'; inp.dispatchEvent(new Event('input',{bubbles:true})); ck.click(); await T.idle();
        var sum=mine.querySelector(':scope>summary').textContent;
        if(sum.indexOf('檢查用附件改名')<0||sum.indexOf('不附')<0)bad.push('改名、取消附上之後那一列還寫舊的('+sum+')');}
      document.querySelector('[data-tab="none"]').click(); await T.idle();
      return bad.join('；');
    ''',
    'no_setup', {'viewports': ['mobile', 'wide'], 'fresh_page': True},
))


CHECKS.append((
    '設定頁分類:手機上每一類、每個標籤的刪除鈕跟名稱同一行,關鍵字在下面,一項一塊',
    r'''
      var bad=[]; document.querySelector('[data-tab="cfg"]').click();
      await T.until(function(){return document.querySelector('#app details[data-fold="cfg:cats"]');},8000);
      var d=document.querySelector('#app details[data-fold="cfg:cats"]'); if(!d.open)d.querySelector('summary').click(); await T.idle();
      var rows=d.querySelectorAll('.cfg-li'); if(!rows.length)bad.push('分類裡沒有類別或標籤');
      [].forEach.call(rows,function(li){
        var nm=li.querySelector('.cfg-in.nm'), x=li.querySelector('.cfg-x'), mt=li.querySelector('.cfg-in.mt');
        var n=nm.getBoundingClientRect(), xr=x.getBoundingClientRect(), m=mt.getBoundingClientRect(), lab=nm.value||'(空白)';
        if(Math.abs((xr.top+xr.bottom)/2-(n.top+n.bottom)/2)>4)bad.push('「'+lab+'」的刪除鈕沒跟名稱同一行');
        if(m.top<n.bottom-1)bad.push('「'+lab+'」的關鍵字沒排在名稱下面');
        if(n.width<120)bad.push('「'+lab+'」的名稱框太窄('+Math.round(n.width)+' px)');
        if(m.width<li.getBoundingClientRect().width-2)bad.push('「'+lab+'」的關鍵字沒佔整行');
        var ic=li.querySelector('.ico'); if(ic&&Math.abs(ic.getBoundingClientRect().top-n.top)>4)bad.push('「'+lab+'」的圖示沒跟名稱同一行');});
      // 公司別名也是 .cfg-li:別名那一段字不能被擠成一欄窄條
      var al=document.querySelector('#app details[data-fold="cfg:alias"]'); if(!al.open){al.querySelector('summary').click(); await T.idle();}
      var seed=document.createElement('div'); seed.className='cfg-li';   // 測試資料沒有別名:放一列跟看板畫的一樣的
      seed.innerHTML='<span class="cfg-file">acme cloud platform → <b>Acme Cloud Platform</b></span><button class="cfg-x" type="button">×</button>';
      al.querySelector('.cfg-help').after(seed);
      [].forEach.call(al.querySelectorAll('.cfg-li'),function(li){var c=li.firstElementChild;
        if(c&&c.getBoundingClientRect().height>2*(parseFloat(getComputedStyle(c).lineHeight)||20))bad.push('公司別名「'+c.textContent.slice(0,12)+'」被擠成窄條、一個字一行');});
      seed.remove();
      document.querySelector('[data-tab="none"]').click(); await T.idle();
      return bad.join('；');
    ''',
    'no_setup', {'viewports': ['mobile'], 'fresh_page': True},
))


CHECKS.append((
    '手機上卡片的按鈕字不被截掉、不超出卡片、不疊到 ⋯(放不下就換到下一行):各分頁,含出錯了的「不是出錯,放回原處(…)」,390 與 320 寬',
    r'''
      var bad=[], F=window.__jobsalvoFlow;
      function go(t){var b=document.querySelector('[data-tab="'+t+'"]'); if(b)b.click(); return !!b;}
      // 先把一張準備履歷中的卡標成出錯了,出錯了那頁才有卡可量
      go('prep'); await T.idle();
      var g=document.querySelector('#app details.cogrp'); if(g&&!g.open){g.querySelector('summary').click(); await T.idle();}
      var a=document.querySelector('#app article[data-fid]'), er=a&&a.querySelector('[data-err]');
      if(!er)return '準備履歷中沒有可以標成出錯了的卡';
      er.click(); await T.idle();
      var n=0;
      for(const t of ['none','prep','ready','ship','sent','techerr']){
        go(t); await T.idle();
        [].forEach.call(document.querySelectorAll('#app details.cogrp:not([open])>summary'),function(s){s.click();}); await T.idle();
        [].forEach.call(document.querySelectorAll('#app article .sr-l>button'),function(b){
          if(!b.checkVisibility())return; n++;
          var r=b.getBoundingClientRect(), row=b.closest('.stage-row').getBoundingClientRect(), more=b.closest('.stage-row').querySelector(':scope>.sr-r');
          if(b.scrollWidth>b.clientWidth+1)bad.push(t+':「'+b.textContent.trim()+'」字被截掉');
          else if(r.right>row.right+1)bad.push(t+':「'+b.textContent.trim()+'」超出卡片右邊');
          else if(more){var m=more.getBoundingClientRect(); if(r.right>m.left&&r.left<m.right&&r.bottom>m.top&&r.top<m.bottom)bad.push(t+':「'+b.textContent.trim()+'」疊到 ⋯');}});
        if(t==='techerr'&&!document.querySelector('#app [data-errback]'))bad.push('出錯了那頁沒有「放回原處」可量');}
      if(n<6)bad.push('只量到 '+n+' 顆按鈕');
      go('none'); await T.idle();
      return bad.join('；');
    ''',
    'no_setup', {'viewports': ['mobile', 'narrow'], 'fresh_page': True},
))


CHECKS.append((
    '已投出卡上 agent 改過結果、可能是這封那兩行:手機上圖示跟字同一行開頭,字長就自己折行',
    r'''
      var bad=[]; document.querySelector('[data-tab="sent"]').click(); await T.idle();
      var g=document.querySelector('#app details.cogrp'); if(!g)return '已投出沒有卡';
      if(!g.open){g.querySelector('summary').click(); await T.idle();}
      var a=document.querySelector('#app article'); if(!a)return '已投出打開那家沒有卡';
      // 測試資料不一定有 agent 改過的回音:放兩行跟看板畫的一樣的(圖示、長字、按鈕)
      var seed=document.createElement('div');
      seed.innerHTML='<div class="fm-line rp-auto">'+a.ownerDocument.querySelector('svg.ic').outerHTML+' 10/20 agent 判斷,照「感謝貴公司的青睞，我願意前往面試，謝謝」改成「面試中」<button class="ap-undo" type="button">不對,復原</button></div>'+
        '<div class="fm-line rp-maybe">'+a.ownerDocument.querySelector('svg.ic').outerHTML+' 可能是這封:面試邀請 10/19 · <a href="#">面試/測驗邀請</a><span class="n">　同一封也對到「另一家 · 工程師」,分不出是哪一張,沒自動改</span><button class="ap-undo" type="button">知道了</button></div>';
      a.appendChild(seed);
      [].forEach.call(seed.children,function(l){
        var icon=l.querySelector('svg.ic').getBoundingClientRect(), r=document.createRange(), tn=l.querySelector('svg.ic').nextSibling;
        r.setStart(tn,1); r.setEnd(tn,2); var ch=r.getClientRects()[0];
        if(!ch||Math.abs((icon.top+icon.bottom)/2-(ch.top+ch.bottom)/2)>6)bad.push(l.className+' 的圖示跟字沒在同一行');
        if(l.scrollWidth>l.clientWidth+1)bad.push(l.className+' 的字沒折行、超出卡片');});
      seed.remove(); document.querySelector('[data-tab="none"]').click(); await T.idle();
      return bad.join('；');
    ''',
    'no_setup', {'viewports': ['mobile'], 'fresh_page': True},
))


CHECKS.append((
    '已投出的卡記成「我不去了」(動作列沒有按鈕):⋯ 在狀態那一行右邊,不自己空一排;記回等回音後退回回到 ⋯',
    r'''
      var bad=[]; document.querySelector('[data-tab="sent"]').click(); await T.idle();
      var g=document.querySelector('#app details.cogrp'); if(g&&!g.open){g.querySelector('summary').click(); await T.idle();}
      var a=document.querySelector('#app article[data-fid]'); if(!a)return '已投出沒有卡';
      var id=a.getAttribute('data-fid'), wd=a.querySelector('[data-oc="wd"]'); if(!wd)return '卡上沒有「我不去了」';
      wd.click(); await T.idle();
      a=document.querySelector('#app article[data-fid="'+id+'"]');
      var row=a&&[].filter.call(a.querySelectorAll('.stage-row:not(.sub)'),function(r){return r.querySelector(':scope>.sr-r');})[0];
      var st=row&&row.querySelector('.stage-done'), more=row&&row.querySelector(':scope>.sr-r');
      if(!st||!more)bad.push('記成我不去了之後找不到狀態或 ⋯');
      else if(row.querySelector('.sr-l>button'))bad.push('記成我不去了之後動作列還有按鈕,這條量不到');
      else{var s=st.getBoundingClientRect(), m=more.getBoundingClientRect(), lh=parseFloat(getComputedStyle(st).lineHeight)||16;
        if(m.top>=s.bottom)bad.push('⋯ 掉到狀態下面自己一排(狀態底 '+Math.round(s.bottom)+',⋯ 頂 '+Math.round(m.top)+')');
        if(s.right>m.left+1)bad.push('狀態疊到 ⋯');
        if(s.height>lh*2.5)bad.push('狀態被擠成 '+Math.round(s.height/lh)+' 行');
        // 還掛著「只有送出頁證據」的:狀態照樣不被擠,⋯ 跟標籤同一行、不落單
        var ev=document.createElement('span'); ev.className='ev-weak'; ev.textContent='只有送出頁證據'; st.after(ev); await T.frame(); await T.frame();
        s=st.getBoundingClientRect(); m=more.getBoundingClientRect(); var e=ev.getBoundingClientRect();
        if(s.height>lh*2.5)bad.push('有「只有送出頁證據」時狀態被擠成 '+Math.round(s.height/lh)+' 行');
        if(m.top>=Math.max(s.bottom,e.bottom)||(m.top>=s.bottom&&m.bottom<=e.top))bad.push('有「只有送出頁證據」時 ⋯ 自己落單一行');
        ev.remove();}
      var w=a&&a.querySelector('[data-oc=""]'); if(!w)bad.push('記成我不去了之後找不到「等回音」');
      else{w.click(); await T.idle(); a=document.querySelector('#app article[data-fid="'+id+'"]');
        if(!a||!a.querySelector('[data-oc=""].on'))bad.push('按「等回音」沒記回去');
        // 退回、沒送成是罕用的,收在 ⋯(#807 第 5 點):記回等回音後要回到 ⋯ 裡
        else if(!a.querySelector('.stage-row:not(.sub) .sr-r [data-back],.stage-row:not(.sub) .sr-r [data-undosent]'))bad.push('記回等回音之後 ⋯ 裡沒有退回或沒送成');}
      return bad.join('；');
    ''',
    'no_setup', {'viewports': ['mobile', 'narrow', 'wide'], 'fresh_page': True},
))


CHECKS.append((
    '⋯ 選單在畫面下緣打開:下面放不下(導覽列、存檔條、讀卡按鈕列都算)就往上開;上下都放不下就開在大的那邊、選單裡捲;開著改畫面大小會重算;公司列與讀卡模式卡上都量',
    r'''
      var bad=[]; document.querySelector('[data-tab="none"]').click(); await T.idle();
      var mbs=[].filter.call(document.querySelectorAll('#app .corow [data-omore]'),function(b){return b.checkVisibility();}), mb=mbs[mbs.length-1];   // 最後一家:捲得到畫面下緣
      if(!mb)return '新職缺沒有公司列的 ⋯';
      // 把那一列捲到畫面下緣(底部導覽列正上方);測試資料頁面短,頁頂先墊一塊空白
      var sp=document.createElement('div'), sp2=document.createElement('div'); sp.style.height=sp2.style.height=innerHeight+'px';
      document.getElementById('app').prepend(sp); document.getElementById('app').append(sp2); await T.frame();
      var nav=document.querySelector('.botnav'), floor=nav&&nav.getBoundingClientRect().height?nav.getBoundingClientRect().top:innerHeight;
      window.scrollBy(0,mb.getBoundingClientRect().bottom-(floor-8)); await T.frame(); await T.frame();
      if(mb.getBoundingClientRect().bottom<floor-60){sp.remove(); sp2.remove(); return '⋯ 捲不到畫面下緣,這條量不到';}
      mb.click(); await T.frame(); await T.frame();
      var m=mb.parentNode.querySelector('.more-m');
      if(!m||m.hidden)return '按 ⋯ 沒打開選單';
      [].forEach.call(m.querySelectorAll('button'),function(b){if(!b.checkVisibility())return;   // 收起來的子選單(改類別)不算
        var r=b.getBoundingClientRect(), x=r.left+r.width/2, y=r.top+r.height/2;
        var hit=y>=0&&y<innerHeight?document.elementFromPoint(x,y):null;
        if(!hit||!m.contains(hit))bad.push('「'+b.textContent.trim()+'」'+(y>=innerHeight||y<0?'在畫面外':'被蓋住('+(hit&&hit.className)+')'));});
      mb.click(); await T.frame();
      // 上下都放不下(像手機橫拿):選單塞到比半個畫面還高,列放在畫面中間;選單要整個在畫面裡、裡面捲得到最後一項
      var mid=Math.round(floor/2); window.scrollBy(0,mb.getBoundingClientRect().top-mid); await T.frame();
      var extra=[]; for(var i=0;i<14;i++){var c=m.querySelector('button').cloneNode(true); c.setAttribute('data-tmp','1'); c.removeAttribute('data-coseed'); m.appendChild(c); extra.push(c);}
      mb.click(); await T.frame(); await T.frame();
      var r=m.getBoundingClientRect();
      if(r.top<-1||r.bottom>floor+1)bad.push('上下都放不下時選單跑出畫面(頂 '+Math.round(r.top)+'、底 '+Math.round(r.bottom)+'、可見到 '+Math.round(floor)+')');
      else if(m.scrollHeight>m.clientHeight+1){m.scrollTop=m.scrollHeight; await T.frame(); var lb=extra[extra.length-1].getBoundingClientRect();
        if(lb.bottom>r.bottom+1)bad.push('選單捲到底還看不到最後一項');}
      mb.click(); await T.frame(); extra.forEach(function(c){c.remove();});
      // 有沒存的改動時,底下的存檔條也算畫面下緣:把它亮出來、移到選單底下,選單不能有一項被它蓋住
      var dk=document.getElementById('savedock'), dk0=dk&&dk.className;
      if(dk){mb.click(); await T.frame(); var mh=m.getBoundingClientRect().height; mb.click(); await T.frame();
        dk.className='savedock on'; await T.frame(); var dr=dk.getBoundingClientRect();
        // 放在「只看導覽列放得下、存檔條算進來就放不下」的位置:選單底會疊進存檔條 50px
        window.scrollBy(0,mb.parentNode.getBoundingClientRect().bottom-(dr.top-14-mh+50)); await T.frame();
        dk.style.left=Math.round(mb.getBoundingClientRect().right-dr.width/2)+'px';
        await T.frame(); mb.click(); await T.frame(); await T.frame();
        [].forEach.call(m.querySelectorAll('button'),function(b){if(!b.checkVisibility())return; var q=b.getBoundingClientRect(), y=q.top+q.height/2, hit=y>=0&&y<innerHeight?document.elementFromPoint(q.left+q.width/2,y):null;
          if(!hit||!m.contains(hit))bad.push('存檔條亮著時「'+b.textContent.trim()+'」'+(hit&&dk.contains(hit)?'被存檔條蓋住':'看不到'));});
        mb.click(); await T.frame(); dk.className=dk0; dk.style.left='';}
      // 開著的時候畫面改大小(手機轉向):重算。開在畫面中間、再把它推到下緣、送一次 resize
      window.scrollBy(0,mb.getBoundingClientRect().top-Math.round(floor/3)); await T.frame(); mb.click(); await T.frame(); await T.frame();
      if(m.classList.contains('up'))bad.push('畫面中間的 ⋯ 就往上開了,轉向那段量不到');
      else{var push=document.createElement('div'); push.style.height=Math.round(floor-mb.getBoundingClientRect().bottom-8)+'px'; mb.closest('.corow').before(push);
        window.dispatchEvent(new Event('resize')); await T.frame(); await T.frame();
        [].forEach.call(m.querySelectorAll('button'),function(b){if(!b.checkVisibility())return; var q=b.getBoundingClientRect(), y=q.top+q.height/2, hit=y>=0&&y<innerHeight?document.elementFromPoint(q.left+q.width/2,y):null;
          if(!hit||!m.contains(hit))bad.push('開著時畫面改大小,「'+b.textContent.trim()+'」沒重算位置(看不到或被蓋住)');});
        push.remove();}
      mb.click(); await T.frame();
      sp.remove(); sp2.remove(); window.scrollTo(0,0);
      // 讀卡模式:卡上的 ⋯ 在底下那條「上一張/跳過」與表態鈕上面,打開不能被它們蓋住
      var go=document.querySelector('[data-rvstart]');
      if(!go)bad.push('沒有「一張一張看」,讀卡模式量不到');
      else{go.click(); await T.idle();
        var rb=[].filter.call(document.querySelectorAll('#app .rv-card [data-omore]'),function(b){return b.checkVisibility();})[0];
        if(!rb)bad.push('讀卡模式的卡上沒有 ⋯');
        else{var floorNow=function(){var f=innerHeight; document.querySelectorAll('.rv-card .rv-navrow,.rv-card .fb-btns,.botnav').forEach(function(b){var q=b.getBoundingClientRect(); if(q.height&&/fixed|sticky/.test(getComputedStyle(b).position))f=Math.min(f,q.top);}); return f;};
          var rm=rb.parentNode.querySelector('.more-m'); rb.click(); await T.frame(); var rh=rm.getBoundingClientRect().height; rb.click(); await T.frame();
          // 卡墊長(桌機的表態列是 sticky,要貼在畫面底才算數),再捲到「只看畫面底放得下、算進按鈕列就放不下」的位置
          var row=rb.closest('.stage-row'), pad=document.createElement('div'), pad2=document.createElement('div'); pad.style.height=pad2.style.height=innerHeight+'px';
          row.before(pad); row.after(pad2); await T.frame();
          var fl=floorNow(); window.scrollBy(0,rb.parentNode.getBoundingClientRect().bottom-(fl-14-rh+50)); await T.frame(); fl=floorNow();
          rb.click(); await T.frame(); await T.frame();
          if(rm.getBoundingClientRect().bottom>fl+1)bad.push('讀卡模式卡上 ⋯ 的選單壓到底下的按鈕列(選單底 '+Math.round(rm.getBoundingClientRect().bottom)+',按鈕列頂 '+Math.round(fl)+')');
          [].forEach.call(rm.querySelectorAll('button'),function(b){if(!b.checkVisibility())return; var q=b.getBoundingClientRect(), y=q.top+q.height/2, hit=y>=0&&y<innerHeight?document.elementFromPoint(q.left+q.width/2,y):null;
            if(!hit||!rm.contains(hit))bad.push('讀卡模式卡上 ⋯ 的「'+b.textContent.trim()+'」看不到或被蓋住');});
          rb.click(); await T.frame(); pad.remove(); pad2.remove();}
        var ex=document.querySelector('[data-rvexit]'); if(ex){ex.click(); await T.idle();}}
      return bad.join('；');
    ''',
    'no_setup', {'viewports': ['mobile', 'wide'], 'fresh_page': True},
))


CHECKS.append((
    '「我的想法」按刪除可以復原:那則照原樣回到原位,伺服器上也回來',
    """
   var add=document.getElementById('note-add'); if(!add)return '找不到新增想法';
   add.click(); add.click();
   var ts=document.querySelectorAll('#notes .note-t'), a=ts[ts.length-2], b=ts[ts.length-1];
   T.type(a,'復原測試甲'); T.leave(a); T.type(b,'復原測試乙'); T.leave(b); await T.idle();
   function texts(){return [].map.call(document.querySelectorAll('#notes .note-t'),function(t){return t.value;});}
   function srv(){return T.state().then(function(s){return (s['__notes__']||[]).map(function(n){return n.t;});});}
   var before=texts(), bad=[];
   a.closest('.note-card').querySelector('.note-del').click(); await T.idle();
   if(texts().indexOf('復原測試甲')>=0)bad.push('按刪除沒有刪掉');
   var u=document.querySelector('#snack.on .snack-undo');
   if(!u)bad.push('刪掉後沒有「復原」(跳的是:'+(T.snack()||'沒跳')+')');
   else{u.click(); await T.idle();
     if(texts().join('|')!==before.join('|'))bad.push('復原後順序或內容不對');
     if((await srv()).indexOf('復原測試甲')<0)bad.push('復原了伺服器上沒回來');
     // 刪除已經存進後台才復原:重新打開看板,順序也要一樣(後台把放回的那則排到最後)
     var f=document.createElement('iframe'); f.style.cssText='position:fixed;left:-9999px;width:400px;height:600px';
     f.src=location.pathname; document.body.appendChild(f); await new Promise(function(r){f.onload=r;});
     var fresh=await T.until(function(){var t=f.contentDocument.querySelectorAll('#notes .note-t'); return t.length>=before.length&&[].map.call(t,function(x){return x.value;});},8000);
     f.remove();
     if(!fresh||fresh.join('|')!==before.join('|'))bad.push('重新打開後順序不對:'+(fresh||[]).slice(-2).join('、'));}
   [].forEach.call(document.querySelectorAll('#notes .note-t'),function(t){if(/^復原測試/.test(t.value))t.closest('.note-card').querySelector('.note-del').click();});
   await T.idle();
   return bad.join('；');
 """
))
CHECKS.append((
    '設定頁「你的履歷」旁的「新增履歷」:按了打開那一塊、跳到新增那一格;收起來的各列右邊有摘要',
    r"""
      var bad=[]; document.querySelector('[data-tab="cfg"]').click();
      await T.until(function(){return document.querySelector('#app [data-cfresgo]');},8000);
      var d=document.querySelector('#app details[data-fold="cfg:resumes"]');
      if(d&&d.open)d.querySelector('summary').click();
      T.press('#app [data-cfresgo]'); await T.frame(); await T.frame();
      d=document.querySelector('#app details[data-fold="cfg:resumes"]');
      if(!d||!d.open)bad.push('按了新增履歷,你的履歷沒打開');
      var nw=document.getElementById('cfg-rnew'), r=nw&&nw.getBoundingClientRect();
      if(!nw||document.activeElement!==nw)bad.push('按了新增履歷,游標不在新履歷名稱那一格');
      else if(r.top<0||r.bottom>innerHeight)bad.push('按了新增履歷,新增那一格不在畫面上');
      ['cfg:search','cfg:research-skills','cfg:preferences','cfg:cats','cfg:apply','cfg:replies','cfg:flow','cfg:agent'].forEach(function(k){
        var s=document.querySelector('#app details[data-fold="'+k+'"] > summary .n');
        if(!s||!s.textContent.trim())bad.push(k+' 收起來右邊沒有摘要');});
      if(d&&d.open)d.querySelector('summary').click();
      document.querySelector('[data-tab="none"]').click(); await T.idle();
      return bad.join('；');
    """,
    'no_setup', {'viewports': ['mobile', 'wide'], 'fresh_page': True},
))


CHECKS.append((
    '公司列 ⋯「跟別家是同一家」:併完只剩一家、張數加總、存進設定的公司別名;可以復原',
    r"""
      var bad=[], name=function(h){return h.querySelector('.coname').textContent;}, cnt=function(h){return +h.querySelector('.con').textContent;};
      // (fresh_page:前面的設定頁檢查可能留下沒存的改動,那時合併會被擋——那是對的,另一條檢查在驗)
      document.querySelector('[data-tab="all"]').click(); await T.idle();
      var hs=[].slice.call(document.querySelectorAll('#app .cohead')).filter(function(h){return name(h)!=='其他';});
      if(hs.length<2)return '示範看板不到兩家公司';
      var A=name(hs[0]), B=name(hs[1]), n=cnt(hs[0])+cnt(hs[1]);
      hs[0].closest('.corow').querySelector('[data-omore]').click(); await T.idle();
      var mb=hs[0].closest('.corow').querySelector('[data-comerge]'); if(!mb)return '公司列 ⋯ 裡沒有「跟別家是同一家」';
      mb.click(); await T.idle();
      var opt=[].slice.call(document.querySelectorAll('#rzmodal [data-comerge-to]')).filter(function(b){return b.getAttribute('data-comerge-to')===B;})[0];
      if(!opt)return '選單裡找不到「'+B+'」';
      opt.click(); await T.idle();
      // 併完要存設定、再重畫;等畫面上那一家真的不見(不看固定秒數)
      await T.until(function(){return [].slice.call(document.querySelectorAll('#app .cohead')).map(name).indexOf(A)<0;});
      var names=[].slice.call(document.querySelectorAll('#app .cohead')).map(name);
      if(names.indexOf(A)>=0)bad.push('併完「'+A+'」還在');
      var hb=[].slice.call(document.querySelectorAll('#app .cohead')).filter(function(h){return name(h)===B;})[0];
      if(!hb||cnt(hb)!==n)bad.push('併完「'+B+'」的張數不是 '+n+'('+(hb&&cnt(hb))+')');
      var st=await fetch('/api/settings').then(function(r){return r.json();});
      if(((((st.settings||{}).board||{}).company_alias)||{})[A.toLowerCase()]!==B)bad.push('公司別名沒存進設定');
      var un=document.querySelector('#snack .snack-undo');
      if(!un)bad.push('併完沒有「復原」');
      else{un.click(); await T.idle();
        if([].slice.call(document.querySelectorAll('#app .cohead')).map(name).indexOf(A)<0)bad.push('按了復原,「'+A+'」沒回來');
        st=await fetch('/api/settings').then(function(r){return r.json();});
        if(((((st.settings||{}).board||{}).company_alias)||{})[A.toLowerCase()])bad.push('按了復原,設定裡的別名還在');}
      document.querySelector('[data-tab="none"]').click(); await T.idle();
      return bad.join('；');
    """,
    'no_setup', {'fresh_page': True},
))


def filled_ship_case(board):
    """一張 agent 填好、停在送出前的可投遞卡(有那段對話)。"""
    import board_doc as bd
    jobs = bd.load(board)['data'].get('jobs') or []
    job = jobs[11]

    def mut(fb):
        entry = fb.setdefault(job['id'], {})
        entry.pop('approve', None)
        entry['app'] = 'ship'
        entry['form'] = {'plat': '測試', 'f': []}
        entry['ds'] = 'parked'
        entry['apply'] = {'stage': 'fill', 'issues': [], 'session': 'board-check-live', 'tab_id': '12345',
                          'delivery': {'method': 'direct_upload'}, 'at': '2026-01-01T00:00:00'}

    bd.set_fb(mut, live=board, by='board_check')
    return {'id': job['id']}


PRE['filled_ship_case'] = filled_ship_case
CHECKS.append((
    '「👀 看現在的頁面」在看板彈窗開:截得到就顯示圖;那一頁不在了就講清楚、彈窗裡直接給重填',
    r"""
      var bad=[]; document.querySelector('[data-tab="ship"]').click(); await T.resync();
      [].slice.call(document.querySelectorAll('#app .cogrp')).forEach(function(d){if(!d.open)d.querySelector('summary').click();});
      await T.idle();
      var c=T.card(P.id); if(!c)return '找不到那張卡';
      var a=c.querySelector('.ap-shot[data-livego]'); if(!a)return '填好的卡沒有「👀 看現在的頁面」';
      var main=c.querySelector('.ap-main'); if(!main||!main.hasAttribute('data-approve'))bad.push('填好、沒被擋的卡,主按鈕不是核准送出');
      var of=window.fetch, cv=document.createElement('canvas'); cv.width=20; cv.height=10;
      var blob=await new Promise(function(r){cv.toBlob(r);});
      window.fetch=function(u,o){if(String(u)==='/api/live/shot'&&o&&o.method==='POST')return Promise.resolve(new Response(blob,{status:200,headers:{'Content-Type':'image/png'}})); return of.apply(this,arguments);};
      var n0=location.href; a.click(); await T.idle(); window.fetch=of;
      var m=document.getElementById('rzmodal');
      if(location.href!==n0)bad.push('點了換頁了(該在看板彈窗開)');
      if(!m||m.style.display!=='flex'||!m.querySelector('img.rzm-pg'))bad.push('截得到的時候彈窗裡沒有那張圖');
      if(m)m.querySelector('.rzm-x').click(); await T.idle();
      window.fetch=function(u,o){if(String(u)==='/api/live/shot'&&o&&o.method==='POST')return Promise.resolve(new Response('x',{status:404})); return of.apply(this,arguments);};
      T.card(P.id).querySelector('.ap-shot[data-livego]').click(); await T.idle(); window.fetch=of;
      m=document.getElementById('rzmodal');
      if(!/不在了/.test(m.textContent))bad.push('那一頁不在了,彈窗沒講');
      if(!m.querySelector('[data-apshot-refill]'))bad.push('那一頁不在了,彈窗裡沒有「讓 agent 重填這張」');
      m.querySelector('.rzm-x').click(); await T.idle();
      // 只是這次接不上(頁面應該還在):照伺服器的話講,不叫他重填
      window.fetch=function(u,o){if(String(u)==='/api/live/shot'&&o&&o.method==='POST')return Promise.resolve(new Response('這次接不上,等一下再按一次',{status:503})); return of.apply(this,arguments);};
      T.card(P.id).querySelector('.ap-shot[data-livego]').click(); await T.idle(); window.fetch=of;
      m=document.getElementById('rzmodal');
      if(!/接不上/.test(m.textContent))bad.push('一時接不上,彈窗沒照伺服器的話講');
      if(m.querySelector('[data-apshot-refill]'))bad.push('只是一時接不上,彈窗卻叫他重填');
      m.querySelector('.rzm-x').click(); await T.idle();
      // agent 正拿著這一頁在送出:伺服器不給截(409),卡上也不該有 👀
      window.fetch=function(u){if(/\/api\/rev/.test(String(u)))return of.apply(this,arguments).then(function(r){return r.json();}).then(function(v){
          v.apply={running:true,url:P.id,stage:'submit',t0:Date.now()/1000}; return new Response(JSON.stringify(v),{status:200,headers:{'Content-Type':'application/json'}});});
        return of.apply(this,arguments);};
      await T.resync(); window.fetch=of;
      var cb=T.card(P.id);
      if(cb&&/正在送出/.test(cb.textContent)&&cb.querySelector('.ap-shot[data-livego]'))bad.push('正在送出的卡上還有 👀(按了伺服器會回 409)');
      if(cb&&!/正在送出/.test(cb.textContent))bad.push('模擬送出中,卡上沒寫正在送出');
      await T.resync();
      document.querySelector('[data-tab="none"]').click(); await T.idle();
      return bad.join('；');
    """,
    'filled_ship_case',
))

CHECKS.append((
    '「👀 看現在的頁面」開著時重截失敗:舊圖標明是幾點的畫面、之後截不到;頁面不在了或連續截不到就停止重截;再截到就拿掉標示',
    r"""
      var bad=[]; document.querySelector('[data-tab="ship"]').click(); await T.resync();
      [].slice.call(document.querySelectorAll('#app .cogrp')).forEach(function(d){if(!d.open)d.querySelector('summary').click();});
      await T.idle();
      var c=T.card(P.id); if(!c)return '找不到那張卡';
      var of=window.fetch, cv=document.createElement('canvas'); cv.width=20; cv.height=10;
      var blob=await new Promise(function(r){cv.toBlob(r);}), n=0, plan=[];
      var ok=function(){return Promise.resolve(new Response(blob,{status:200,headers:{'Content-Type':'image/png','X-Refresh':'0.1'}}));};
      window.fetch=function(u,o){if(String(u)!=='/api/live/shot'||!o||o.method!=='POST')return of.apply(this,arguments);
        var k=plan[Math.min(n,plan.length-1)]; n++;
        return k==='ok'?ok():Promise.resolve(new Response(k==='gone'?'那一頁已經不在了':'這次接不上,等一下再按一次',{status:k==='gone'?404:503}));};
      // 打開,等排好的那幾次重截都截過了(每 0.1 秒一次)
      var open=async function(p){plan=p; n=0; T.card(P.id).querySelector('.ap-shot[data-livego]').click();
        await T.until(function(){return n>=p.length;},10000); await T.frame();
        return document.getElementById('rzmodal');};
      var close=async function(m){m.querySelector('.rzm-x').click(); await T.idle();};
      try{
        // 截到一張之後一直截不到:舊圖留著,但要標是哪一刻的、之後截不到;連續幾次就不再每 0.1 秒重截
        var m=await open(['ok','fail','fail','fail']);
        if(!m.querySelector('img.rzm-pg'))bad.push('之前截到的圖不見了');
        if(!/截不到/.test(m.textContent))bad.push('之後截不到,還把舊圖當成現在的頁面(沒標是哪一刻的畫面)');
        if(!/\d\d:\d\d/.test(m.textContent))bad.push('沒寫舊圖是幾點的畫面');
        var n1=n; if(!await T.stays(function(){return n===n1;},1000))bad.push('一直截不到還在重截(已經截了 '+n+' 次)');
        await close(m);
        // 那一頁不在了:第一次就停,講清楚
        m=await open(['ok','gone']);
        if(!/不在了/.test(m.textContent))bad.push('重截時頁面不在了,彈窗沒講');
        if(n>2)bad.push('頁面不在了還一直重截:'+n+' 次');
        await close(m);
        // 一時截不到、之後又截到:標示拿掉
        m=await open(['ok','fail','ok']);
        if(/截不到/.test(m.textContent))bad.push('又截到了,還掛著「之後截不到」');
        await close(m);
      } finally { window.fetch=of; }
      document.querySelector('[data-tab="none"]').click(); await T.idle();
      return bad.join('；');
    """,
    'filled_ship_case',
))

CHECKS.append((
    '「這一頁要你處理的」填好的那一行直接有「👀 看頁面」:按了就在看板裡彈出那一頁,不用他去找那張卡',
    r"""
      var bad=[]; document.querySelector('[data-tab="ship"]').click(); await T.resync();
      var b=document.querySelector('.todo [data-livego="'+CSS.escape(P.id)+'"]');
      if(!b)return '「這一頁要你處理的」那一行沒有「👀 看頁面」';
      var of=window.fetch, asked=null;
      window.fetch=function(u,o){if(String(u)==='/api/live/shot'&&o&&o.method==='POST'){asked=JSON.parse(o.body).u;
        return Promise.resolve(new Response(new Blob(['x'],{type:'image/jpeg'})));}
        return of.apply(this,arguments);};
      b.click(); await T.idle(); window.fetch=of;
      var m=document.getElementById('rzmodal');
      if(!asked)bad.push('按了沒有去截那一頁');
      else if(asked!==P.id)bad.push('截的不是這張:'+asked);
      if(!m||!m.querySelector('.ap-shotbox'))bad.push('沒有在看板裡彈出那一頁');
      else m.querySelector('.rzm-x').click();
      await T.idle(); document.querySelector('[data-tab="none"]').click(); await T.idle();
      return bad.join('；');
    """,
    'filled_ship_case',
))

CHECKS.append((
    '每一頁最上面「🚀 填表進度」列出填好的卡,不用點進「可以投了」;那一行直接有「👀 看頁面」',
    r"""
      var bad=[]; document.querySelector('[data-tab="none"]').click(); await T.resync();
      var box=document.getElementById('filllistbar');
      if(!box||!box.querySelector('.fl-d'))return '別的頁最上面沒有「🚀 填表進度」';
      if(!/填好 \d+/.test(box.textContent))bad.push('標題沒寫填好幾張:'+box.textContent.slice(0,80));
      var row=box.querySelector('.fl-ok [data-livego="'+CSS.escape(P.id)+'"]');
      if(!row)bad.push('填好的那張不在清單裡,或那一行沒有「👀 看頁面」');
      if(!box.querySelector('.fl-ok [data-fillgo="'+CSS.escape(P.id)+'"]'))bad.push('卡名點不到那張卡');
      return bad.join('；');
    """,
    'filled_ship_case',
))



def human_check_ship_case(board):
    """一張可投遞卡:agent 去填,那個網站停在真人驗證(Cloudflare),填不了。"""
    import board_doc as bd
    jobs = bd.load(board)['data'].get('jobs') or []
    job = next(j for j in jobs[12:] if str(j['id']).startswith('http'))

    def mut(fb):
        entry = fb.setdefault(job['id'], {})
        entry.pop('approve', None)
        entry['app'] = 'ship'
        entry['form'] = {'plat': '測試', 'f': []}
        entry['ds'] = 'stuck'
        entry['apply'] = {'stage': 'fill', 'issues': ['卡住:要本人登入'],
                          'block': {'kind': 'human', 'text': '網站要本人登入或驗證'},
                          'session': 'board-check-cf', 'tab_id': '777', 'at': '2026-01-01T00:00:00'}

    bd.set_fb(mut, live=board, by='board_check')
    return {'id': job['id']}


PRE['human_check_ship_case'] = human_check_ship_case
CHECKS.append((
    '網站要本人登入或驗證、agent 停下的卡:照實講要他做什麼,並給「👀」讓他把那一頁叫到面前接手(#371 接手)',
    r"""
      var bad=[]; document.querySelector('[data-tab="ship"]').click(); await T.resync();
      [].slice.call(document.querySelectorAll('#app .cogrp')).forEach(function(d){if(!d.open)d.querySelector('summary').click();});
      await T.idle();
      var c=T.card(P.id); if(!c)return '找不到那張卡';
      if(!/本人登入或驗證/.test(c.textContent))bad.push('卡上沒講網站要本人登入或驗證');
      if(!/修改/.test(c.textContent))bad.push('沒講處理完按「修改」接著填');
      if(!c.querySelector('[data-livego]'))bad.push('沒有「👀」可以把那一頁叫到面前接手');
      if(!/手機用遠端桌面 App 連過去/.test((document.querySelector('#app .todo')||{}).textContent||''))bad.push('只有手機時沒講怎麼登入(#645)');
      document.querySelector('[data-tab="none"]').click(); await T.idle();
      return bad.join('；');
    """,
    'human_check_ship_case',
))

def unfilled_ship_case(board):
    """一張可投遞卡:表單答案都確認過,但 agent 還沒填過(沒有 apply)。"""
    import board_doc as bd
    jobs = bd.load(board)['data'].get('jobs') or []
    if len(jobs) < 11:
        raise ValueError('示範看板少於十一張卡')
    job = jobs[10]

    def mut(fb):
        entry = fb.setdefault(job['id'], {})
        for k in ('apply', 'approve', 's', 'ds'):
            entry.pop(k, None)
        entry['app'] = 'ship'
        entry['form'] = {'plat': '測試', 'f': []}

    bd.set_fb(mut, live=board, by='board_check')
    return {'id': job['id']}


PRE['unfilled_ship_case'] = unfilled_ship_case
CHECKS.append((
    '可投遞:agent 還沒填過的卡不給核准,原因寫在卡上(不是只在滑鼠提示),主按鈕是「讓 agent 填這張」',
    r"""
      var bad=[]; document.querySelector('[data-tab="ship"]').click(); await T.resync();
      [].slice.call(document.querySelectorAll('#app .cogrp')).forEach(function(d){if(!d.open)d.querySelector('summary').click();});
      await T.idle();
      var c=T.card(P.id); if(!c)return '找不到那張可投遞卡';
      var ap=c.querySelector('[data-approve]');
      if(!ap)bad.push('沒有核准鈕(該有,只是按不下去)');
      else if(!ap.disabled)bad.push('還沒填過就能核准(真的送出會叫不回那段對話,整筆作廢)');
      var why=c.querySelector('.ap-why');
      if(!why||!/還沒填這張/.test(why.textContent))bad.push('卡上沒寫為什麼不能核准');
      var main=c.querySelector('.ap-main');
      if(!main||!/填這張/.test(main.textContent)||(main.getAttribute('data-runone')||'').indexOf('apply|')!==0)
        bad.push('主按鈕不是「讓 agent 填這張」');
      var vd=c.querySelector('.vd-b');
      if(vd&&vd.offsetParent&&ap&&vd.getBoundingClientRect().top<ap.getBoundingClientRect().top)bad.push('核准鈕排在履歷切換下面(要捲過履歷才按得到)');
      return bad.join('；');
    """,
    'unfilled_ship_case',
))


CHECKS.append((
    '設定頁:四組分好;改了東西存檔列亮起來、黏在畫面底下;頁首寫設定還沒存;沒存就切走先問',
    r"""
      var bad=[]; document.querySelector('[data-tab="cfg"]').click(); await T.idle();
      var g=[].slice.call(document.querySelectorAll('#app .cfg-grp')).map(function(x){return x.textContent;});
      if(g.join('|')!=='你的資料|找缺與判斷|投遞|Agent 與系統')bad.push('分組不對:'+g.join('|'));
      var sv=document.getElementById('cfg-save'); if(!sv)return bad.concat('沒有存檔列').join('；');
      if(sv.classList.contains('dirty'))bad.push('沒改東西存檔列就亮著');
      if(getComputedStyle(sv).position!=='sticky')bad.push('沒改東西時存檔列沒有黏在底下(存檔狀態要一直看得到)');
      var jb=[].slice.call(document.querySelectorAll('#app .cfg-jump [data-cfjump]'));
      if(jb.length!==4)bad.push('頁頂跳到各組的鈕不是四顆:'+jb.length);
      for(const b of jb){var k=b.getAttribute('data-cfjump'); T.press('#app [data-cfjump="'+k+'"]'); await T.frame(); await T.frame();
        var hd=document.getElementById('cfg-g-'+k), r=hd&&hd.getBoundingClientRect(), tb=document.getElementById('tabs').getBoundingClientRect(), top=tb.width<innerWidth/2?0:tb.bottom;   // 桌機分頁在左邊側欄,不擋上面
        if(!r||r.top<top-1||r.bottom>innerHeight)bad.push('按「'+b.textContent+'」沒跳到那一組('+(r?Math.round(r.top):'找不到')+')');}
      window.scrollTo(0,0); await T.frame();
      var ag=document.querySelector('details[data-fold="cfg:agent"]'); ag.querySelector('summary').click(); await T.idle();
      var inp=document.querySelector('[data-cfa-model="0"]'), v0=inp.value;
      T.type(inp,v0+'x'); await T.idle();
      if(!document.getElementById('cfg-save').classList.contains('dirty'))bad.push('改了東西存檔列沒亮');
      if(getComputedStyle(document.getElementById('cfg-save')).position!=='sticky')bad.push('改了東西存檔列沒有黏在底下');
      // 頁首不寫「已存」,寫「設定還沒存」而且點得到
      if(!document.querySelector('#savebar [data-gotab="cfg"]'))bad.push('有沒存的設定,頁首還是寫已存');
      // 沒存就切走:先擋下來問(存好再走／放棄改動／留在這裡),按留在這裡就還在設定頁、剛打的字還在
      document.querySelector('[data-tab="none"]').click(); await T.idle();
      var ask=document.querySelector('#rzmodal [data-cfleave="stay"]');
      if(!ask)bad.push('沒存就切走,沒有先問');
      else{
        // 對話框語意:讀屏知道這是要他決定的對話框、標題是什麼;焦點在框裡、Tab 不跑到背景;Esc = 留在這裡
        var ov=document.getElementById('rzmodal'), lb=document.getElementById(ov.getAttribute('aria-labelledby')||'-');
        if(ov.getAttribute('role')!=='alertdialog'||ov.getAttribute('aria-modal')!=='true')bad.push('離開設定的對話框沒有 alertdialog／aria-modal');
        if(!lb||!/還沒存/.test(lb.textContent))bad.push('離開設定的對話框沒有用標題當名字');
        if(!ov.contains(document.activeElement))bad.push('離開設定的對話框打開時焦點沒進框裡');
        var fs=[].slice.call(ov.querySelectorAll('button')).filter(function(x){return x.offsetParent!==null;});
        fs[fs.length-1].focus(); document.dispatchEvent(new KeyboardEvent('keydown',{key:'Tab',bubbles:true,cancelable:true}));
        if(document.activeElement!==fs[0])bad.push('離開設定的對話框按 Tab 跑出框外');
        document.dispatchEvent(new KeyboardEvent('keydown',{key:'Escape',bubbles:true})); await T.idle();
        if(document.querySelector('#rzmodal [data-cfleave]')&&ov.style.display==='flex')bad.push('離開設定的對話框按 Esc 沒關');
        if(!document.querySelector('#tabs [data-tab="cfg"][aria-current="page"]'))bad.push('按 Esc 卻切走了(Esc 應該是留在這裡)');
        document.querySelector('[data-tab="none"]').click(); await T.idle();
        T.press('#rzmodal [data-cfleave="stay"]'); await T.idle();
        if(!document.querySelector('#tabs [data-tab="cfg"][aria-current="page"]'))bad.push('按了留在這裡卻切走了');
        inp=document.querySelector('[data-cfa-model="0"]'); if(!inp||inp.value!==v0+'x')bad.push('按了留在這裡,剛打的字不見了');}
      inp=document.querySelector('[data-cfa-model="0"]'); if(inp)T.type(inp,v0);
      await T.idle();
      if(!/已存/.test(document.getElementById('savebar').textContent))bad.push('改回原樣,頁首沒回到已存');
      // 放棄改動再走:切過去、改動丟掉
      inp=document.querySelector('[data-cfa-model="0"]'); T.type(inp,v0+'y'); await T.idle();
      document.querySelector('[data-tab="none"]').click(); await T.idle();
      if(!document.querySelector('#rzmodal [data-cfleave="drop"]'))bad.push('第二次切走沒有先問');
      else{T.press('#rzmodal [data-cfleave="drop"]');
        if(!await T.until(function(){return !!document.querySelector('#tabs [data-tab="none"][aria-current="page"]');},8000))bad.push('按了放棄改動沒有切過去');
        document.querySelector('[data-tab="cfg"]').click(); await T.idle();
        inp=document.querySelector('[data-cfa-model="0"]'); if(inp&&inp.value!==v0)bad.push('按了放棄改動,改的字還在');}
      document.querySelector('[data-tab="none"]').click(); await T.idle();
      return bad.join('；');
    """,
    'no_setup', {'fresh_page': True},   # 從乾淨的頁面開始:前面的檢查可能留下沒存的設定改動
))


# 資料夾沒在存版、舊資料沒有退回點沒轉(#301):不擋找缺,但環境檢查要攤開、標 ⚠️、寫怎麼處理,設定頁版本紀錄那列也要寫
CHECKS.append((
    '設定頁環境檢查:資料夾版本紀錄沒在存、舊資料沒轉,環境檢查攤開標 ⚠️ 寫處理方式,版本紀錄那列也寫',
    r"""
      var bad=[], f0=window.fetch;
      window.fetch=function(u,o){
        if(String(u)!=='/api/settings'||(o&&o.method))return f0.apply(this,arguments);
        return f0.apply(this,arguments).then(function(r){return r.json();}).then(function(st){
          st.doctor={ok:true,checks:[{key:'python',label:'Python',ok:true,detail:'3.12'},
            {key:'folder_history',label:'資料夾版本紀錄',ok:false,required:false,warn:true,
             detail:'bc-history-reason',fix:'bc-history-fix'}]};
          st.git_history={available:true,message:'版本紀錄未啟用：bc-history-reason',fix:'bc-history-fix',
                          conversion:'bc-conversion-skipped',pending:false};
          return new Response(JSON.stringify(st),{headers:{'Content-Type':'application/json'}});});
      };
      try{
        document.querySelector('[data-tab="cfg"]').click(); await T.idle(); await T.idle();
        if(document.querySelector('details[data-fold="cfg:doctor"]'))bad.push('有要處理的提醒,環境檢查還是收成一行');
        var doc=Array.from(document.querySelectorAll('.cfg-check')).filter(function(e){return /環境檢查/.test(e.textContent);})[0];
        var text=doc?doc.textContent:'';
        if(!/有要處理的提醒/.test(text))bad.push('環境檢查標題沒說有要處理的提醒');
        var hrow=Array.from(doc?doc.querySelectorAll('.cfg-file'):[]).filter(function(e){return /^\s*資料夾版本紀錄｜bc-history-reason/.test(e.textContent);})[0];
        if(!hrow||!hrow.querySelector('svg.ic[data-i="triangle-alert"]'))bad.push('版本紀錄那一列沒標警告圖示或沒寫原因');
        if(!/處理方式：bc-history-fix/.test(text))bad.push('版本紀錄那一列沒寫處理方式');
        var all=document.body.textContent;
        var srow=Array.from(document.querySelectorAll('.cfg-file')).filter(function(e){return /^\s*版本紀錄未啟用：bc-history-reason/.test(e.textContent);})[0];
        if(!srow||!srow.querySelector('svg.ic[data-i="triangle-alert"]')||!/bc-conversion-skipped/.test(all)
           ||(all.match(/處理方式：bc-history-fix/g)||[]).length<2)
          bad.push('設定頁版本紀錄那列沒寫原因、沒轉的轉換或處理方式');
      }finally{
        window.fetch=f0;
        document.querySelector('[data-tab="none"]').click(); await T.idle();
      }
      return bad.join('；');
    """,
    'no_setup', {'fresh_page': True},
))


# 找缺條件(#458):每一格填一遍都存進設定、重畫後還在;不合理的值擋下來講哪一格、不存;按找缺時條件跟著請求走
CHECKS.append((
    '找缺條件:每一格填完就存、重畫後還在;不合理的值講出哪一格、不存;按找缺時條件一起帶上',
    r"""
      var bad=[], orig=null;
      var post=function(u,b){return fetch(u,{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(b)}).then(function(r){return r.json();});};
      var terms=async function(){var st=await fetch('/api/settings').then(function(r){return r.json();}); return (st.effective.search||{}).terms||{};};
      var open=function(){var d=document.getElementById('finddet'); if(d&&!d.open)d.querySelector('summary').click();};
      var cell=function(k){return document.querySelector('#findrow [data-fterm="'+k+'"]');};
      var fill=function(k,v){var c=cell(k); c.value=v; c.dispatchEvent(new Event('change',{bubbles:true}));};
      try{
        orig=(await fetch('/api/settings').then(function(r){return r.json();})).settings;
        open(); await T.idle();
        var want={posted_days:7,applicants_max:10,salary_min:50000,exp_max:3,location:'台北 遠端'};
        for(var k in want){ if(!cell(k)){bad.push('找缺面板沒有「'+k+'」這一格'); continue;} fill(k,String(want[k])); await T.idle(); }
        var findrow=document.querySelector('#findrow');
        if(findrow&&findrow.textContent.indexOf('查不到就排除')>=0)bad.push('找缺條件還提供未核實欄位排除選項');
        var got=await terms();
        for(var k2 in want){ if(got[k2]!==want[k2])bad.push(k2+' 存成 '+JSON.stringify(got[k2])+'(填的是 '+want[k2]+')'); }
        if(got.strict)bad.push('設定仍接受查不到就排除');
        // 重畫後還在
        document.querySelector('[data-tab="like"]').click(); await T.idle();
        document.querySelector('[data-tab="none"]').click(); await T.idle(); open(); await T.idle();
        if(!cell('salary_min')||cell('salary_min').value!=='50000')bad.push('重畫後薪資那一格不見了');
        // 不合理的值:講哪一格、不存
        fill('posted_days','-3'); await T.idle();
        if(!/上架/.test(T.snack()))bad.push('上架填 -3 沒講是哪一格(看到:'+T.snack().slice(0,40)+')');
        if((await terms()).posted_days!==7)bad.push('上架填 -3 還是存進去了');
        fill('posted_days','7'); await T.idle();
        // 按找缺時條件一起帶上(攔下請求,不真的跑)
        var sent=null, f0=window.fetch;
        window.fetch=function(u,o){if(/\/api\/run\/research/.test(String(u))){sent=JSON.parse(o.body); return Promise.resolve(new Response('{"ok":false,"msg":"check"}',{status:409}));} return f0.apply(this,arguments);};
        try{var b=document.querySelector('#findrow [data-find="wide"]'); if(b){b.click(); await T.idle();}}finally{window.fetch=f0;}
        if(!sent)bad.push('按「更廣」沒送出找缺請求');
        else if(!sent.terms||sent.terms.salary_min!==50000)bad.push('找缺請求沒帶條件:'+JSON.stringify(sent.terms));
      }finally{
        if(orig)await post('/api/settings',{settings:orig});
        await T.idle();
      }
      return bad.join('；');
    """,
    'no_setup', {'fresh_page': True},
))


# 設定頁手上的是打開時讀的那一份、存的時候送整份:別處剛存的值(找缺那一列的分鐘數、另一個分頁)不能被蓋回去
CHECKS.append((
    '設定頁存檔:別處剛存的找缺分鐘數,回設定頁改別的再存不會蓋回去;手上是舊的就擋下來、給「重新讀取」;第一次打開只讀一次設定',
    r"""
      var bad=[], realTimeout=window.setTimeout, orig=null;
      var post=function(u,b){return fetch(u,{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(b)}).then(function(r){return r.json();});};
      var minutes=async function(){var st=await fetch('/api/settings').then(function(r){return r.json();}); return (st.effective.search||{}).find_minutes;};
      var flags=function(){var sd=document.querySelector('details[data-fold="cfg:search"]'); if(sd&&!sd.open)sd.querySelector('summary').click();
        return document.querySelector('textarea[data-cfl="search.flag_words"]');};
      try{
        orig=(await fetch('/api/settings').then(function(r){return r.json();})).settings;
        // 第一次打開只讀一次(伺服器每讀一次就跑一遍環境檢查,開 codex、claude 查登入)
        var gets=0, f0=window.fetch;
        window.fetch=function(u,o){if(String(u)==='/api/settings'&&!(o&&o.method))gets++; return f0.apply(this,arguments);};
        try{document.querySelector('[data-tab="cfg"]').click(); await T.idle(); await T.idle();}finally{window.fetch=f0;}
        if(gets!==1)bad.push('第一次打開設定頁讀了 '+gets+' 次設定');
        // 1. 去「🆕 新職缺」把找缺那一列的分鐘數改成 37(同一支 API),回設定頁改別的、按儲存
        document.querySelector('[data-tab="none"]').click(); await T.idle();
        await post('/api/settings/find_minutes',{minutes:37});
        document.querySelector('[data-tab="cfg"]').click(); await T.idle(); await T.idle();
        T.type(flags(),'bc-flag-1');
        window.setTimeout=function(fn,ms){return ms===700?0:realTimeout.apply(window,arguments);};   // 存好後的重新載入先擋掉
        document.querySelector('[data-cfsave]').click(); await T.idle(); await T.idle();
        var m1=await minutes(); if(m1!==37)bad.push('回設定頁改別的再存,找缺分鐘數被蓋回 '+m1);
        // 2. 設定頁改了還沒存,別處又把分鐘數改成 41:按儲存要擋下來,不能拿手上的舊那份蓋回去
        T.type(flags(),'bc-flag-2');
        await post('/api/settings/find_minutes',{minutes:41});
        document.querySelector('[data-cfsave]').click(); await T.idle(); await T.idle();
        var m2=await minutes(); if(m2!==41)bad.push('手上是舊的那份也照存,分鐘數被蓋回 '+m2);
        var said=T.snack()+' '+(document.getElementById('cfg-save')||{}).textContent;
        if(!/別的地方改過/.test(said))bad.push('擋下來沒講原因(看到:'+said.trim().slice(0,60)+')');
        var rl=document.querySelector('[data-cfreload]');
        if(!rl)bad.push('沒有「重新讀取」可以按');
        else{rl.click(); await T.idle(); await T.idle();
          if(document.getElementById('cfg-save').classList.contains('dirty'))bad.push('按了重新讀取還顯示有改動');
          if(flags().value.indexOf('bc-flag-2')>=0)bad.push('按了重新讀取,畫面還是舊的那份');}
      }finally{
        await T.idle(); window.setTimeout=realTimeout;
        if(orig)await post('/api/settings',{settings:orig});
        document.querySelector('[data-tab="none"]').click(); await T.idle();
      }
      return bad.join('；');
    """,
    'no_setup', {'fresh_page': True},
))


CHECKS.append((
    '設定頁存檔:重讀設定時沒存的改動留著(按開機自動啟動會重讀);有沒存的改動時切去別頁先問',
    r"""
      var bad=[], before=(await fetch('/api/settings').then(function(r){return r.json();})).settings;
      var note=function(){var pf=document.querySelector('details[data-fold="cfg:preferences"]'); if(pf&&!pf.open)pf.querySelector('summary').click();
        return document.querySelector('textarea[data-cft="preferences_custom"]');};
      document.querySelector('[data-tab="cfg"]').click(); await T.idle();
      var ta=note(); T.type(ta,ta.value+'\n還沒存的一句 bc-keep');
      // 開機自動啟動那顆按了會重讀設定(副本裡伺服器只回「這是副本」,不會真的裝)
      var sv=document.querySelector('[data-cfservice]'); if(!sv)return '找不到開機自動啟動的按鈕';
      sv.click(); await T.idle(); await T.idle();
      if(note().value.indexOf('bc-keep')<0)bad.push('按了開機自動啟動,打到一半的字不見了');
      if(!document.getElementById('cfg-save').classList.contains('dirty'))bad.push('重讀之後存檔列變成「沒有改動」');
      // 有沒存的改動時切去別頁(卡片上的合併公司在那裡)先擋下來問;按留在這裡,打到一半的字還在
      document.querySelector('[data-tab="all"]').click(); await T.idle();
      if(!document.querySelector('#rzmodal [data-cfleave="stay"]'))bad.push('有沒存的改動,切去別頁沒有先問');
      else{T.press('#rzmodal [data-cfleave="stay"]'); await T.idle();}
      if(note().value.indexOf('bc-keep')<0)bad.push('沒切走,打到一半的字卻不見了');
      // 擋合併的訊息叫他「先存或放棄」:設定頁要有「放棄改動」,按了回到沒有改動、剛打的字丟掉
      var dc=document.getElementById('cfg-discard');
      if(!dc||dc.hidden)bad.push('有沒存的改動,設定頁卻沒有「放棄改動」');
      else{dc.click(); await T.idle(); await T.idle();
        if(document.getElementById('cfg-save').classList.contains('dirty'))bad.push('按了放棄改動,存檔列還是有改動');
        if(note().value.indexOf('bc-keep')>=0)bad.push('按了放棄改動,剛打的字還在');}
      var cm=document.getElementById('rzmodal'); if(cm&&cm.style.display==='flex'){var x=cm.querySelector('.rzm-x'); if(x)x.click();}
      await fetch('/api/settings',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({settings:before})});
      document.querySelector('[data-tab="none"]').click(); await T.idle();
      return bad.join('；');
    """,
    'no_setup', {'fresh_page': True},   # 留下沒存的改動:下一條要從乾淨的頁面開始(fresh_page)
))


def lang_case(_board):
    """一份履歷有中文和英文兩個檔(示範資料只有中文)。透過設定 API 放好,原本的設定回傳給檢查自己還原。"""
    settings = sandbox('/api/settings', timeout=60)['settings']
    original = copy.deepcopy(settings)
    files = {}
    for lang in ('zh', 'en'):
        rel = f'resume/bc-lang/{lang}/bc-lang.md'
        sandbox('/api/file?path=' + rel, f'# {lang}'.encode('utf-8'), method='PUT', headers={'User-Agent': 'board-check'},
                timeout=60, raw=True)
        files[lang] = rel
    resume = settings.setdefault('resume', {})
    resume['langs'] = ['zh', 'en']
    resume['resumes'] = list(resume.get('resumes') or []) + [
        {'id': 'bc-lang', 'name': '雙語檢查版', 'enabled': True, 'files': files}]
    sandbox('/api/settings', {'settings': settings}, timeout=60)
    return {'original': original}


PRE['lang_case'] = lang_case
CHECKS.append((
    '設定頁細節:取消勾一種語言,那個語言的檔一起拿掉(可以復原),存得進去',
    r"""
      var bad=[], realTimeout=window.setTimeout;
      var box=function(){var d=document.querySelector('details[data-fold="cfg:resumes"]'); if(d&&!d.open)d.querySelector('summary').click();
        return document.querySelector('input[data-cflang="en"]');};
      try{
        document.querySelector('[data-tab="cfg"]').click(); await T.idle();
        var en=box(); if(!en||!en.checked)return '示範設定沒有勾英文';
        en.click(); await T.idle();
        if(document.querySelector('[data-cfup="resume|bc-lang|en"]'))bad.push('取消勾英文,英文那一列還在');
        var undo=document.querySelector('#snack.on .snack-undo');
        if(!undo)bad.push('拿掉英文版的檔沒有「復原」');
        else{undo.click(); await T.idle();
          if(!box().checked||!document.querySelector('[data-cfup="resume|bc-lang|en"]'))bad.push('按了復原,英文和它的檔沒回來');
          box().click(); await T.idle();}
        window.setTimeout=function(fn,ms){return ms===700?0:realTimeout.apply(window,arguments);};
        document.querySelector('[data-cfsave]').click(); await T.idle(); await T.idle();
        if(/沒存成/.test(T.snack()))bad.push('取消勾英文後存不進去:'+T.snack().slice(0,80));
        var st=await fetch('/api/settings').then(function(r){return r.json();});
        var r=((st.settings.resume||{}).resumes||[]).filter(function(x){return x.id==='bc-lang';})[0]||{};
        if((r.files||{}).en)bad.push('存好的設定裡英文版的檔還在');
        if(!(r.files||{}).zh)bad.push('中文版的檔被一起拿掉了');
      }finally{
        await T.idle(); window.setTimeout=realTimeout;
        await fetch('/api/settings',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({settings:P.original})});
        document.querySelector('[data-tab="none"]').click(); await T.idle();
      }
      return bad.join('；');
    """,
    'lang_case', {'fresh_page': True},
))


CHECKS.append((
    '設定頁細節:找缺與判斷的做法跟改履歷的規則分開列;存找缺做法時講的是找缺做法',
    r"""
      var bad=[], orig=(await fetch('/api/settings').then(function(r){return r.json();})).settings;
      try{
        document.querySelector('[data-tab="cfg"]').click(); await T.idle();
        var rs=document.querySelector('details[data-fold="cfg:research-skills"]'); if(!rs.open)rs.querySelector('summary').click(); await T.idle();
        document.querySelector('[data-cfresearch-copy="judge"]').click();
        var nm=document.querySelector('[data-cfresearch-name="judge"]'); T.type(nm,'bc 判斷做法');
        document.querySelector('[data-cfresearch-save="judge"]').click();
        await T.until(function(){return /已存好|失敗/.test(T.snack());},15000); var said=T.snack();
        if(/改履歷的規則/.test(said)||!/找缺與判斷的做法/.test(said))bad.push('存找缺做法時講成:'+said.slice(0,50));
        await T.idle(); await T.idle();
        var res=document.querySelector('details[data-fold="cfg:resumes"]'); if(!res.open)res.querySelector('summary').click();
        var sk=document.querySelector('details[data-fold="cfg:skills"]'); if(!sk.open)sk.querySelector('summary').click(); await T.idle();
        var rsel=document.querySelector('select[data-cf^="resume.resumes."][data-cf$=".skill"]');
        if(!rsel)bad.push('找不到履歷的「改履歷的規則」選單');
        else if([].some.call(rsel.options,function(o){return /bc 判斷做法/.test(o.textContent);}))bad.push('履歷的「改履歷的規則」選單列出了找缺與判斷的做法');
        if(/bc 判斷做法/.test(sk.textContent))bad.push('「🪄 改履歷的規則」清單列出了找缺與判斷的做法');
        var jsel=document.querySelector('select[data-cf="research.skills.judge"]');
        if(!jsel||![].some.call(jsel.options,function(o){return /bc 判斷做法/.test(o.textContent);}))bad.push('判斷的選單沒有剛存的那份');
        var msg=await fetch('/api/settings',{method:'POST',headers:{'Content-Type':'application/json'},
          body:JSON.stringify({settings:Object.assign({},orig,{research:{skills:{judge:'custom/skills/bc-missing.md'}}})})}).then(function(r){return r.json();});
        if(/skill|custom\/skills/.test(msg.msg||''))bad.push('找不到做法的訊息用了 skill 或資料夾路徑:'+(msg.msg||'').slice(0,60));
      }finally{
        await T.idle();
        await fetch('/api/settings',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({settings:orig})});
        document.querySelector('[data-tab="none"]').click(); await T.idle();
      }
      return bad.join('；');
    """,
    'no_setup', {'fresh_page': True},
))


CHECKS.append((
    '設定頁細節:改了又改回原樣、刪掉再按「復原」,存檔列回到「沒有改動」',
    r"""
      var bad=[], clean=function(){return !document.getElementById('cfg-save').classList.contains('dirty');};
      document.querySelector('[data-tab="cfg"]').click(); await T.idle();
      var ag=document.querySelector('details[data-fold="cfg:agent"]'); if(!ag.open)ag.querySelector('summary').click(); await T.idle();
      var inp=document.querySelector('[data-cfa-model="0"]'), v0=inp.value;
      T.type(inp,v0+'x'); await T.frame();
      if(clean())bad.push('改了東西存檔列沒亮');
      T.type(inp,v0); await T.frame();
      if(!clean())bad.push('改回原樣還顯示有改動');
      var res=document.querySelector('details[data-fold="cfg:resumes"]'); if(!res.open)res.querySelector('summary').click(); await T.idle();
      var del=document.querySelector('[data-cfresdel]');
      if(!del)bad.push('沒有履歷可以刪');
      else{del.click(); await T.idle();
        var undo=document.querySelector('#snack.on .snack-undo'); if(!undo)bad.push('刪履歷沒有復原');
        else{undo.click(); await T.idle(); if(!clean())bad.push('刪掉再按復原,還顯示有改動');}}
      document.querySelector('[data-tab="none"]').click(); await T.idle();
      return bad.join('；');
    """,
    'no_setup', {'fresh_page': True},
))
CHECKS.append((
    '設定頁只改一欄,存檔只送那一欄(他沒碰過的預設不會跟著寫進設定檔)',
    r"""
      // 送出去的內容攔下來看,不真的存(存好會重新載入頁面)
      var sent=null, f0=window.fetch;
      window.fetch=function(u,o){if(String(u)!=='/api/settings'||!o||o.method!=='POST')return f0.apply(this,arguments);
        sent=JSON.parse(o.body); return Promise.resolve(new Response('{"ok":false,"msg":"bc"}',{status:400}));};
      try{document.querySelector('[data-tab="cfg"]').click(); await T.idle();
        var ta=document.querySelector('#app [data-cfl="search.flag_words"]'); if(!ta)return '設定頁找不到「要小心」那一格';
        T.type(ta,ta.value+'\nbc-only-this'); document.querySelector('#app [data-cfsave]').click(); await T.until(function(){return sent;});
      }finally{window.fetch=f0;}
      document.getElementById('cfg-discard').click(); await T.idle(); document.querySelector('[data-tab="none"]').click();
      var keys=Object.keys((sent||{}).set||{}).concat(Object.keys((sent||{}).texts||{}));
      return keys.join()==='search.flag_words'?'':'只改「要小心」,存檔送了:'+(keys.join('、')||JSON.stringify(sent).slice(0,80));
    """,
    'no_setup', {'fresh_page': True},
))


CHECKS.append((
    '設定頁細節:手機上點設定頁的輸入框不會自動放大(字級至少 16px)',
    r"""
      document.querySelector('[data-tab="cfg"]').click(); await T.idle();
      document.querySelectorAll('#app details.fold').forEach(function(d){d.open=true;}); await T.idle();
      var small=[].slice.call(document.querySelectorAll('#app .cfg-in')).map(function(x){
        return x.offsetParent?parseFloat(getComputedStyle(x).fontSize):16;}).filter(function(px){return px<16;});
      document.querySelector('[data-tab="none"]').click(); await T.idle();
      return small.length?small.length+' 個輸入框字級小於 16px(例:'+small[0]+'px),iOS 點下去會放大':'';
    """,
    'no_setup', {'fresh_page': True, 'viewports': ['mobile']},
))


CHECKS.append((
    '設定頁細節:執行環境、思考強度、速度的選單寫白話(Codex、Claude Code,不是 claude-code、xhigh);快速講明比較耗額度',
    r"""
      var bad=[];
      document.querySelector('[data-tab="cfg"]').click(); await T.idle();
      var ag=document.querySelector('details[data-fold="cfg:agent"]'); if(!ag.open)ag.querySelector('summary').click(); await T.idle();
      var txt=function(sel){var s=document.querySelector(sel); return s?[].map.call(s.options,function(o){return o.textContent;}):[];};
      var rt=txt('[data-cfa-runtime="0"]'), ef=txt('[data-cfa-effort="0"]'), sp=txt('[data-cfa-speed="0"]');
      if(rt.join('|')!=='Codex|Command Code|Claude Code')bad.push('執行環境寫成:'+rt.join('、'));
      if(ef.some(function(x){return /^[a-z]+$/.test(x);}))bad.push('思考強度寫成代號:'+ef.join('、'));
      if(sp.length&&!sp.some(function(x){return /快速/.test(x)&&/額度/.test(x);}))bad.push('「快速」沒講比較耗額度:'+sp.join('、'));
      var vals=[].map.call(document.querySelector('[data-cfa-runtime="0"]').options,function(o){return o.value;});
      if(vals.join('|')!=='codex|command-code|claude-code')bad.push('選項的值被改了(存進設定的要是代號):'+vals.join('、'));
      document.querySelector('[data-tab="none"]').click(); await T.idle();
      return bad.join('；');
    """,
    'no_setup', {'fresh_page': True},
))


CHECKS.append((
    '設定頁細節:上傳檔案時其他改動有錯存不進去,講清楚檔案傳好了、設定沒存成(不是「上傳失敗」)',
    r"""
      var bad=[], orig=(await fetch('/api/settings').then(function(r){return r.json();})).settings;
      try{
        document.querySelector('[data-tab="cfg"]').click(); await T.idle();
        var fl=document.querySelector('details[data-fold="cfg:flow"]'); if(!fl.open)fl.querySelector('summary').click(); await T.idle();
        T.type(document.querySelector('[data-cf="flow.fill_max"]'),'很多張');   // 別的地方先填錯、還沒存
        var res=document.querySelector('details[data-fold="cfg:resumes"]'); if(!res.open)res.querySelector('summary').click(); await T.idle();
        var inp=document.querySelector('input[data-cfup^="resume|"]'); if(!inp)return '找不到履歷的上傳鈕';
        var dt=new DataTransfer(); dt.items.add(new File(['# bc'],'bc-upload.md',{type:'text/markdown'}));
        inp.files=dt.files; inp.dispatchEvent(new Event('change',{bubbles:true}));
        await T.until(function(){return /傳好了|失敗|沒存成/.test(T.snack());},15000); await T.idle(); await T.idle();
        var said=T.snack();
        if(/^上傳失敗/.test(said)||!/傳好了/.test(said)||!/沒存成/.test(said))bad.push('畫面說:'+said.slice(0,80));
        if(!/bc-upload\.md/.test(res.textContent+document.querySelector('details[data-fold="cfg:resumes"]').textContent))bad.push('那一列沒顯示剛傳好的檔');
      }finally{
        await T.idle();
        await fetch('/api/settings',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({settings:orig})});
        document.querySelector('[data-tab="none"]').click(); await T.idle();
      }
      return bad.join('；');
    """,
    'no_setup', {'fresh_page': True},   # 留下沒存的改動:下一條要從乾淨的頁面開始
))


CHECKS.append((
    '設定頁 ego:兩家依序使用共用工作區,不再配對外掛',
    r"""
      var bad=[];
      document.querySelector('[data-tab="cfg"]').click(); await T.idle();
      var ag=document.querySelector('details[data-fold="cfg:agent"]'); if(!ag.open)ag.querySelector('summary').click();
      if(!ag.textContent.includes('ego'))bad.push('沒有 ego 說明');
      if(document.querySelector('[data-cfbrowser="claude"]'))bad.push('還要求分家配對');
      document.querySelector('[data-cfagentadd]').click(); await T.idle();
      var boxes=()=>[].slice.call(document.querySelectorAll('[data-cfa-browser]'));
      var first=boxes()[0],last=boxes().at(-1);if(!first.checked)first.click();
      boxes().at(-1).click(); await T.idle();
      if(!boxes()[0].checked||!boxes().at(-1).checked)bad.push('不能兩家依序使用 ego');
      var rt=document.querySelectorAll('[data-cfa-runtime]');var sel=rt[rt.length-1];
      sel.value='claude-code';sel.dispatchEvent(new Event('change',{bubbles:true}));await T.idle();
      if(!document.querySelector('[data-cfbrowser="setup"]'))bad.push('沒有共用檢查 ego');
      // 這裡改的設定不存:切走時會問,選放棄改動(不然停在設定頁,下一條重載後還在這頁)
      document.querySelector('[data-tab="none"]').click(); await T.idle();
      T.press('#rzmodal [data-cfleave="drop"]'); await T.until(function(){return document.querySelector('#tabs [data-tab="none"][aria-current="page"]')&&!document.querySelector('#rzmodal');},5000);
      return bad.join('；');
    """, 'no_setup', {'fresh_page':True},
))

CHECKS.append((
    '設定頁 ego:未完成第一次匯入就說原因,檢查期間按鈕停用',
    r"""
      var bad=[],f0=window.fetch;
      window.fetch=function(u,o){if(String(u)==='/api/settings/browser')return new Promise(()=>{});
        var r=f0.apply(this,arguments);if(String(u)!=='/api/settings'||(o&&o.method==='POST'))return r;
        return r.then(x=>x.json()).then(d=>{d.ego={ok:false,installed:true,imported:false,reason:'ego 尚未完成第一次匯入'};
          return new Response(JSON.stringify(d),{headers:{'Content-Type':'application/json'}});});};
      try{
        document.querySelector('[data-tab="cfg"]').click(); await T.idle();
        var ag=document.querySelector('details[data-fold="cfg:agent"]');if(!ag.open)ag.querySelector('summary').click();
        if(!ag.textContent.includes('尚未完成第一次匯入'))bad.push('沒有講未匯入');
        var btn=document.querySelector('[data-cfbrowser="setup"]');btn.click();await T.idle();
        if(!btn.disabled||!btn.textContent.includes('檢查中'))bad.push('檢查中按鈕沒停用');
      }finally{window.fetch=f0;document.querySelector('[data-tab="none"]').click();await T.idle();}
      return bad.join('；');
    """, 'no_setup', {'fresh_page':True},
))

CHECKS.append((
    '幽靈職缺:判斷看出來的,卡片上標「👻 可能是幽靈職缺」和理由',
    r"""
      var hit=[];
      for(const tab of ['none','like','meh','dislike','grow','all','prep','ready','ship','sent']){
        var t=document.querySelector('[data-tab="'+tab+'"]'); if(!t)throw new Error('找不到分頁'); t.click(); await T.idle();
        document.querySelectorAll('#app .cohead').forEach(function(h){if(!h.parentNode.open)h.click();}); await T.idle();
        hit=[].slice.call(document.querySelectorAll('#app .repost-note')).filter(function(n){return /幽靈職缺/.test(n.textContent);});
        if(hit.length)break;}
      document.querySelector('[data-tab="none"]').click(); await T.idle();
      if(!hit.length)return '有幽靈職缺標記的示範卡,卡片上看不到標記';
      if(!/刊登已經/.test(hit[0].textContent))return '標記沒有寫理由';
      return '';
    """,
))


def speech_case(board):
    # 題庫放三題只有一段逐字稿的:整段英文 150 字、中文 42 字、中文夾英文
    import board_doc as bd, interview_bank as ib
    en, zh = ' '.join(['word'] * 150), '字' * 42
    def mut(data, _fb):
        bank = data.get('bank') or {}
        for i, (t, s) in enumerate((('估時英文', en), ('估時中文', zh), ('估時中文夾英文', zh + ' LLM Ops'))):
            bank = ib.apply(bank, 'put', {'id': f'bc_speech{i}', 't': t, 'cat': '其他', 'script': s})
        data['bank'] = bank
    bd.set_data(mut, live=board)
    return {'ids': ['bc_speech0', 'bc_speech1', 'bc_speech2']}


PRE['speech_case'] = speech_case
CHECKS.append((
    '面試講稿估時:有中文的段落照原本數字元,整段英文數單字,英文稿不會被估成好幾倍',
    r'''
      var bad=[], t=document.querySelector('[data-tab="iv"]'); if(!t)return '沒有 🎤 面試準備那一籤';
      t.click(); await T.idle();
      var tb=document.querySelector('#app [data-ivview="bank"]'); if(tb){tb.click(); await T.idle();}   // 題目在「題庫」那一籤
      // 有中文的段落照原本數非空白字元(使用者的語速是照這個量的),夾的英文也算字元
      [['英文 150 字',60],['中文 42 字',10],['中文夾英文',11]].forEach(function(c,i){
        var row=document.querySelector('#app details.ivrow[data-iv="'+P.ids[i]+'"]'), d=row&&row.querySelector('[data-ivdur]');
        if(!d){bad.push(c[0]+':題目上沒有估時'); return;}
        var m=/≈(\d+):(\d+)/.exec(d.textContent), got=m?(+m[1])*60+(+m[2]):-1;
        if(Math.abs(got-c[1])>1)bad.push(c[0]+' 估 '+d.textContent+',應該約 '+c[1]+' 秒');});
      document.querySelector('[data-tab="none"]').click(); await T.idle();
      return bad.join('；');
    ''',
    'speech_case', {'fresh_page': True},
))


CHECKS.append((
    '一張一張看(寬螢幕):左邊是這一輪的清單,點哪一列就看哪一張;勾「只看標了沒寫原因的」只剩那幾列',
    r'''
      var bad=[], card=function(){return document.querySelector('#app .rv-card article[data-fid]');};
      if(P&&P.added)await T.resync();
      document.querySelector('[data-tab="none"]').click(); await T.idle();
      document.querySelector('[data-rvstart]').click(); await T.idle();
      var list=document.querySelector('#app .rv-list');
      if(!list||!list.offsetWidth)return '寬螢幕沒有左邊的清單';
      var rows=list.querySelectorAll('[data-rvat]'), n=+((document.querySelector('#app .rv-pos')||{}).textContent||'/0').split('/')[1];
      if(rows.length!==n)bad.push('清單 '+rows.length+' 列,這一輪是 '+n+' 張');
      if(document.querySelectorAll('#app article[data-fid]').length!==1)bad.push('清單的列被畫成卡片了');
      var cur=list.querySelector('.rv-row.cur'); if(!cur||cur.getAttribute('data-rvat')!=='0')bad.push('目前這張沒有標在清單上');
      var fid0=card().getAttribute('data-fid'), s0=((await T.state())[fid0]||{}).s||'';
      var want=s0==='meh'?'grow':'meh';
      card().querySelector('.fb-b[data-s="'+want+'"]').click(); await T.idle();
      await T.until(function(){var c=card(); return c&&c.getAttribute('data-fid')!==fid0;},4000);
      var r0=document.querySelector('#app [data-rvat="0"]');
      var rm=r0&&r0.querySelector('.rv-row-m svg.ic');
      if(!rm||rm.getAttribute('data-i')!=={meh:'meh',grow:'trending-up'}[want])bad.push('標完清單那一列看不出標了什麼');
      // 點回第一張補原因
      r0.click(); await T.idle();
      if(!card()||card().getAttribute('data-fid')!==fid0)bad.push('點清單那一列沒換到那一張');
      await T.idle();
      if(!card()||card().getAttribute('data-fid')!==fid0)bad.push('點回去之後又被自動換走');
      var f=document.querySelector('#app [data-rvnoreason]'); f.click(); await T.idle();
      var left=[].slice.call(document.querySelectorAll('#app [data-rvat]')).map(function(x){return x.getAttribute('data-rvat');});
      if(!s0&&left.join(',')!=='0')bad.push('勾了只看沒寫原因的,剩下的列不對:'+left.join(','));
      document.querySelector('#app [data-rvnoreason]').click(); await T.idle();
      if(!s0){card().querySelector('.fb-b[data-s="'+want+'"]').click(); await T.idle(); await T.idle();}
      document.querySelector('#app [data-rvexit]').click(); await T.idle();
      return bad.join('；');
    ''',
    'review_cards', {'viewports': ['wide']},
))


CHECKS.append((
    '看完的公司列(整列淡掉)打開 ⋯:選單不跟著變淡、不被下面幾列蓋住,點得到',
    r'''
      var bad=[]; document.querySelector('[data-tab="all"]').click(); await T.idle();
      var hs=document.querySelectorAll('#app summary.cohead'); if(hs.length<2)return '公司列不到兩列,蓋不蓋得住測不出來';
      var head=hs[0]; head.classList.add('done');
      var mb=head.closest('.corow').querySelector(':scope>.more [data-omore]'); if(!mb)return '公司列沒有 ⋯';
      mb.click(); await T.idle();
      var m=head.closest('.corow').querySelector(':scope>.more>.more-m'); if(!m||m.hidden)return '⋯ 點了沒打開';
      var op=1; for(var x=m;x&&x!==document.body;x=x.parentElement)op*=+getComputedStyle(x).opacity;
      if(op<0.99)bad.push('選單是半透明的(opacity '+op.toFixed(2)+')');
      m.scrollIntoView({block:'center'}); await T.idle();
      [].slice.call(m.querySelectorAll('button')).forEach(function(b){
        var r=b.getBoundingClientRect(), hit=document.elementFromPoint(r.left+r.width/2,r.top+r.height/2);
        if(!hit||!b.contains(hit))bad.push('「'+b.textContent.trim()+'」被 '+(hit?hit.tagName+'.'+hit.className:'畫面外')+' 蓋住,點不到');});
      document.body.click(); await T.idle(); head.classList.remove('done');
      return bad.join('；');
    ''',
))


def settings_preview_case(_board):
    """示範資料沒有可預覽的履歷:透過設定 API 放一份假的 .md。頁面要重新載入才會重讀設定
    (前面的檢查打開過設定頁,頁面上留著舊的那份),原本的設定回傳給檢查自己還原。"""
    url = shot.SB_URL[0]
    settings = sandbox('/api/settings', timeout=60)['settings']
    original = copy.deepcopy(settings)
    put = urllib.request.Request(url + '/api/file?path=resume/bc-preview.md', data='# 示範履歷'.encode('utf-8'),
                                 method='PUT', headers={'Origin': url, 'User-Agent': 'board-check'})
    urllib.request.urlopen(put, timeout=60)
    resume = settings.setdefault('resume', {})
    lang = (resume.get('langs') or ['zh'])[0]
    resume['resumes'] = list(resume.get('resumes') or []) + [
        {'id': 'bc-preview', 'name': '預覽檢查', 'enabled': True, 'files': {lang: 'resume/bc-preview.md'}}]
    save = urllib.request.Request(url + '/api/settings', data=json.dumps({'settings': settings}, ensure_ascii=False).encode('utf-8'),
                                  method='POST', headers={'Origin': url, 'Content-Type': 'application/json'})
    urllib.request.urlopen(save, timeout=60)
    return {'original': original}


PRE['settings_preview_case'] = settings_preview_case
CHECKS.append((
    '看板自己的檔(設定頁「👁 預覽」、卡片上的附件)在看板裡彈窗看,不另開分頁、不下載',
    r'''
      var bad=[];
      document.querySelector('[data-tab="cfg"]').click(); await T.idle();
      document.querySelectorAll('#app details.fold').forEach(function(d){d.open=true;}); await T.idle();
      if(document.querySelector('#app a[href*="source-preview"]'))bad.push('預覽還是一個另開分頁的連結');
      var b=document.querySelector('#app [data-srcpv*="bc-preview"]');
      if(!b)bad.push('設定頁找不到那份履歷的「👁 預覽」');
      else{b.click();
        // 馬上看:預覽圖還沒產出時伺服器回 404,彈窗會自己關掉改成一句提示,那是另一件事
        var ov=document.getElementById('rzmodal');
        if(!ov||ov.style.display!=='flex'||!ov.querySelector('.rzm-pg'))bad.push('點「👁 預覽」沒有在看板裡彈出預覽');
        await T.idle();
        if(ov&&ov.style.display==='flex')ov.querySelector('.rzm-x').click();
        else if(!/還沒有 PDF 預覽/.test(T.snack()))bad.push('預覽圖讀不到,沒有說一聲(只剩破圖或什麼都沒有)');}
      await fetch('/api/settings',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({settings:P.original})});
      // 每一頁:指向看板自己檔案(/api/…)的連結,不能只是另開分頁(看頁面、預覽有自己的彈窗處理)
      var tabs=['none','all','prep','ready','ship','sent'];
      for(var i=0;i<tabs.length;i++){var t=document.querySelector('[data-tab="'+tabs[i]+'"]'); if(!t)throw new Error('找不到分頁');
        t.click(); await T.idle(); T.open(0); await T.idle();
        [].slice.call(document.querySelectorAll('#app a[target="_blank"][href^="/api/"]')).forEach(function(a){
          if(!a.hasAttribute('data-apshot')&&!a.hasAttribute('data-srcpv'))bad.push(tabs[i]+' 頁「'+a.textContent.trim()+'」另開分頁');});}
      document.querySelector('[data-tab="none"]').click(); await T.idle();
      return bad.join('；');
    ''',
    'settings_preview_case', {'fresh_page': True},
))


# PR 預覽(#809/#811):副本不是正式看板,伺服器不給這個入口,所以頁面重寫成「正式看板」的樣子,GitHub 那邊用假的
# (PR 清單、開關預覽都由頁面裡這個假回應答,不碰 GitHub、也不真的起預覽看板);看使用者會看到的:
# 開預覽 → 打開預覽的連結、關掉 → 回到開預覽、推了新的 → 換成最新推送、開不起來 → 寫原因而且是醒目的顏色。
CHECKS.append((
    'PR 預覽:開預覽、換成最新推送、關掉、開不起來都看得到結果',
    r"""
      var bad=[], of=window.fetch, oo=window.open, ops=[], pend=0, sha='a1', st={state:'off'}, failNext=true, port=4321;
      var orig=await (await of.call(window,location.href,{cache:'no-store'})).text();
      var html=orig.replace(/"pr_previews":\s*false/,'"pr_previews": true');
      if(html===orig)throw new Error('頁面資料裡找不到 pr_previews');
      window.open=function(){return null;};
      window.fetch=function(u,o){
        if(String(u).indexOf('/api/pr-previews')!==0)return of.apply(this,arguments);
        var out, body=o&&o.body?JSON.parse(o.body):null;
        if(body){ops.push(body.op);
          if(body.op==='close'){st={state:'off'}; out={ok:true,state:'off'};}
          else if(failNext){failNext=false; out={ok:false,msg:'開不起來:假的原因'};}
          else{st={state:'ready',port:port,sha:sha}; out={ok:true,state:'ready',port:port,sha:sha};}}
        else if(String(u).indexOf('status=1')>=0)out={ok:true,states:{'815':st}};
        else out={ok:true,prs:[{number:815,title:'假的 PR',branch:'claude/815-x',updated:'2026-11-23T00:00:00Z',
          url:'https://example.test/pull/815',diff:'https://example.test/pull/815/files',sha:sha,summary:'假的摘要',preview:st}]};
        pend++;   // 假回應也算「還在路上」:面板打開時讀清單的那次沒回來之前不往下按,不然它晚到會把按下去的結果蓋掉
        return new Promise(function(r){setTimeout(function(){pend--; r(new Response(JSON.stringify(out),{status:200,headers:{'Content-Type':'application/json'}}));},0);});};
      var settle=async function(){await T.until(function(){return pend===0;},5000); await T.frame();};
      var list=function(){return document.getElementById('prvlist');};
      var has=function(sel){return !!(list()&&list().querySelector(sel));};
      var btn=function(op){return list()&&list().querySelector('[data-prv="'+op+'"]');};
      var label=function(op){var b=btn(op); return b?b.textContent.trim():'';};
      // document.write 換內容不換 window:先停掉前一份 board.js 排的計時(每 20 秒同步),不然兩份看板一起打 API
      var swap=function(h){var last=setTimeout(function(){},0); for(var i=1;i<=last;i++){clearTimeout(i); clearInterval(i);}
        document.open(); document.write(h); document.close();};
      try{
      swap(html);
      await T.until(function(){return document.getElementById('ptog');},8000);
      if(!document.getElementById('ptog'))bad.push('正式看板上沒有「PR 預覽」');
      else{
        T.press('#ptog');
        await T.until(function(){return has('.prv-row');},5000); await settle();
        if(!/#815/.test(list().textContent))bad.push('清單沒列出開著的 PR');
        if(label('open')!=='開預覽')bad.push('還沒開的 PR 沒有「開預覽」');
        // 開不起來:寫原因、換成「再試一次」,原因要醒目(跟旁邊的字不同色)
        T.press('#prvlist [data-prv="open"]');
        await T.until(function(){return has('.prv-bad');},5000);
        var m=has('.prv-bad')&&list().querySelector('.prv-bad');
        if(!m||!/假的原因/.test(m.textContent))bad.push('開不起來沒有寫原因');
        else if(getComputedStyle(m).color===getComputedStyle(m.parentNode).color)bad.push('開不起來的原因跟旁邊的字同色,看不出出錯');
        if(label('open')!=='再試一次')bad.push('開不起來後沒有「再試一次」');
        // 再試一次 → 好了:有打開預覽的連結、有關掉、還沒有新推送就沒有「換成最新推送」
        T.press('#prvlist [data-prv="open"]');
        await T.until(function(){return has('.prv-go');},5000);
        var go=has('.prv-go')&&list().querySelector('.prv-go');
        if(!go||!/:4321\//.test(go.href))bad.push('開好了沒有指向預覽看板的連結');
        if(!btn('close'))bad.push('開好了沒有「關掉」');
        if(btn('open'))bad.push('沒有新推送卻出現「換成最新推送」');
        // PR 又推了新的:收起再打開面板重讀清單,出現「換成最新推送」,按了換成新的
        sha='b2'; T.press('#ptog'); await settle(); T.press('#ptog'); await settle();
        await T.until(function(){return label('open')==='換成最新推送';},5000);
        if(label('open')!=='換成最新推送')bad.push('PR 有新推送卻沒有「換成最新推送」');
        else{T.press('#prvlist [data-prv="open"]');
          await T.until(function(){return has('.prv-go');},5000);
          if(btn('open')||!has('.prv-go'))bad.push('換成最新推送後按鈕還在');}
        // 關掉 → 回到「開預覽」,打開預覽的連結不見
        T.press('#prvlist [data-prv="close"]');
        await T.until(function(){return label('open')==='開預覽';},5000);
        if(label('open')!=='開預覽'||has('.prv-go'))bad.push('關掉後沒有回到「開預覽」');
        if(ops.join()!=='open,open,open,close')bad.push('送給伺服器的動作不對:'+ops.join());
      }
      }finally{window.fetch=of; window.open=oo; swap(orig);}
      await T.until(function(){var a=document.getElementById('app'); return a&&a.children.length;},8000);
      await T.resync();
      return bad.join('；');
    """,
    'no_setup', {'fresh_page': True},
))


CHECKS.append((
    '可投遞頁:驗收總表收成一行,不擋在卡片前面',
    r"""
      var bad=[]; document.querySelector('[data-tab="ship"]').click(); await T.idle();
      var sf=document.querySelector('#app .stbar.bad');
      // 有清單的總表要收起來(details 沒打開);只有一行字(沒有清單)的本來就是一行
      if(sf&&(sf.tagName==='DETAILS'?sf.open:!!sf.querySelector('ul')))bad.push('驗收總表一進來就攤開');
      document.querySelector('[data-tab="none"]').click(); await T.idle();
      return bad.join('；');
    """,
))

def weak_submission_evidence_case(board):
    """在看板副本安排只有送出頁證據的已投遞卡。"""
    import board_doc as bd
    parsed = bd.load(board)
    jobs = parsed['data'].get('jobs') or []
    if not jobs:
        raise ValueError('示範看板沒有職缺,無法驗送出頁證據標記')
    job = jobs[0]
    evidence = '已查信箱與可讀平台應徵紀錄,仍未找到確認信或平台紀錄;目前只有送出頁證據'

    def mut(fb):
        fb.setdefault(job['id'], {}).update(app='sent', ds='sent', sent_by='manual', sent_at='2026-09-20', ev=evidence)

    bd.set_fb(mut, live=board, by='board_check')
    return {'id': job['id'], 'evidence': evidence}


PRE['weak_submission_evidence_case'] = weak_submission_evidence_case
CHECKS.append((
    '只有送出頁證據時顯示弱證據標記',
    r"""
      var bad=[], tab=document.querySelector('[data-tab="sent"]');
      if(!tab)return '找不到已投遞分頁';
      tab.click(); await T.resync();
      [...document.querySelectorAll('#app .cohead')].forEach(function(h){if(!h.parentNode.open)h.click();});
      await T.idle();
      var card=T.card(P.id);
      if(!card)return '找不到已投遞的測試卡';
      var mark=card.querySelector('.ev-weak');
      if(!mark||!mark.textContent.includes('只有送出頁證據'))bad.push('尚未查到第二來源時沒有顯示弱證據標記');
      var state=await T.state();
      if(!(state[P.id]||{}).ev)bad.push('確認第二來源前,測試卡缺少弱證據資料');
      return bad.join('；');
    """,
    'weak_submission_evidence_case',
))


def checked_reply_date_case(board):
    """在副本放一張已完整查過來源但沒有回音的卡。"""
    import board_doc as bd
    parsed = bd.load(board)
    jobs = parsed['data'].get('jobs') or []
    if not jobs:
        raise ValueError('示範看板沒有職缺,無法驗查過回音日期')
    job = jobs[0]
    checked_at = '2026-09-25'

    def mut(fb):
        fb.setdefault(job['id'], {}).update(
            app='sent', ds='sent', sent_by='manual', sent_at='2026-09-20',
            replies={'items': [], 'at': checked_at},
        )

    bd.set_fb(mut, live=board, by='board_check')
    return {'id': job['id'], 'label': '9/25 查過，沒有回音'}


PRE['checked_reply_date_case'] = checked_reply_date_case
CHECKS.append((
    '沒有回音的卡片顯示最近查過日期',
    r"""
      var tab=document.querySelector('[data-tab="sent"]');
      if(!tab)return '找不到已投遞分頁';
      tab.click(); await T.resync();
      [...document.querySelectorAll('#app .cohead')].forEach(function(h){if(!h.parentNode.open)h.click();});
      await T.idle();
      var card=T.card(P.id);
      return !card?'找不到已投遞的測試卡':
        (card.textContent.includes(P.label)?'':'卡片沒有顯示「'+P.label+'」');
    """,
    'checked_reply_date_case',
))


# 快版(--fast)跳過的:這幾條要等副本上的假流程(job_fake)真的跑完,或等代投核准後 8 秒的反悔期,
# 一條就 10~60 秒,合起來佔完整版一半以上的時間。規矩本身沒變,只是改介面時先不等它們。
SLOW=('代投:','幫你填表:','代投修改:','找新職缺:','找新職缺面板','找缺紀錄:','跑準備區:',
      '無障礙 WCAG 2.2 AA:','步數:','第一屏:')


def flow_on(board):
    """開自動流程,並放一份「驗收過、沒有問題」的結果(示範看板沒有;沒有的話推進可投遞一律被擋,那是對的)。"""
    import board_doc as bd
    import board_status
    bd.set_data(lambda d, _fb: d.__setitem__('status', {'schema_version': board_status.SCHEMA_VERSION,
                                                         'at': '2026-01-01 00:00', 'issues': []}), live=board)
    # 一條他確認過的答案:檢查裡把它標成「改過、網頁待重打」,看自動流程會不會叫 agent 重打
    # 挑一張還沒碰過的卡,先放一份用到它的表單(agent 填表時照記那幾欄):答案改了才有欄位可標重打。
    # 只放這一張:同一份副本後面的檢查還要用其他卡
    def put(d):
        fb = d['fb']
        fb.setdefault('__ans__', []).append({'k': 'bc_refix', 'q': '檢查用的題目', 'zh': '測試', 'v': 'test'})
        fid = next((j['id'] for j in d['data']['jobs'] if not j.get('bk') and not j.get('dead') and not fb.get(j['id'])), None)
        if fid:
            fb[fid] = {'form': {'plat': '沙箱', 'f': [{'q': '檢查用的題目', 'src': 'bank', 'k': 'bc_refix'}]}}
        return fid
    fid = bd.rewrite(put, board, by='board_check')
    shot.flow(like_to_prep=True, auto_prep=True, auto_advance=True, auto_fill=True)
    return {'fid': fid}


PRE['flow_on'] = flow_on
FLOW_OFF_JS = r"""
      var cur=await fetch('/api/settings').then(function(r){return r.json();}), se=cur.settings||{};
      se.flow={like_to_prep:false,auto_prep:false,auto_advance:false,auto_fill:false,replies_at:''};
      await fetch('/api/settings',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({settings:se})});
"""
PREP_STOP_JS = r"""
      await fetch('/api/run/prep/stop',{method:'POST',headers:{'Content-Type':'application/json'},body:'{}'});
      await T.until(async function(){var v=await fetch('/api/rev').then(function(x){return x.json();}); return !(v.prep||{}).running;},10000);
"""
CHECKS.append((
    '自動流程:按 👍 的新卡自己準備、進可投遞、讓 agent 填好就停在送出前,不會自己送出;填完換了履歷會擋核准、自己重填一次;答案改過會等他停手再自己重打',
    r"""
      var bad=[], m, s;
      try{
      document.querySelector('[data-tab="none"]').click(); await T.idle();
      var fid=P.fid; if(!fid)return '副本上沒有還沒碰過的卡';
      [].slice.call(document.querySelectorAll('#app .cohead')).forEach(function(h){if(!h.parentNode.open)h.click();});
      await T.idle(); if(!T.card(fid))return '找不到那張卡';
      T.mood(fid,'like'); await T.idle();
      s=await T.state(); if((s[fid]||{}).app!=='prep')bad.push('按 👍 沒有加入準備(app='+(s[fid]||{}).app+')');
      var ok=await T.until(async function(){s=await T.state(); m=s[fid]||{}; return m.app==='sent'||(m.app==='ship'&&m.ds==='parked'&&m.form);},45000);
      if(m.app==='sent')bad.push('自己送出了');
      if(!ok||m.app==='sent')return bad.concat('45 秒內沒有自己走到可投遞、填好(app='+(m||{}).app+')').join('；');
      if(!await T.stays(async function(){m=(await T.state())[fid]||{}; return m.app==='ship'&&!m.approve;},6000))
        bad.push('填好之後自己往下走了(app='+m.app+(m.approve?',核准了':'')+')');
      await T.resync();
      document.querySelector('[data-tab="ship"]').click(); await T.idle();
      [].slice.call(document.querySelectorAll('#app .cogrp')).forEach(function(d){if(!d.open&&d.querySelector('[data-k]'))d.querySelector('summary').click();});
      await T.idle();
      var card=T.card(fid); if(!card)return bad.concat('可投遞頁找不到那張卡').join('；');
      var main=card.querySelector('.ap-main'); if(!main||!main.hasAttribute('data-approve'))bad.push('填好的卡主按鈕不是「✅ 核准送出」');
      // 填完才換履歷(看板上換履歷／語言、收下客製版都送「換檔」事件 → 上傳的是舊檔):核准要擋,自動流程重填一次
      await T.ds(fid,[['files_changed',{why:'測試:履歷換了'}]]);
      s=await T.state();
      var p=((await fetch('/api/next').then(function(r){return r.json();}))[fid]||{}).send;   // 後台的下一步:確認過的能不能送
      if(!/履歷換過了/.test(p||''))bad.push('換了履歷,核准規則沒擋('+p+')');
      var re=await T.until(async function(){s=await T.state(); return !((s[fid]||{}).apply||{}).stale&&(s[fid]||{}).ds!=='stale';},25000);
      if(!re)bad.push('換了履歷之後沒有自己重填');
      if(((s[fid]||{}).app)==='sent')bad.push('重填之後自己送出了');
      // 答案改過(表單上用到那條的欄位標 refill):卡上寫「會自動重打」、不列進要他處理的;停手一下就叫回同一隻 agent 重打
      // (表單上那一欄是 flow_on 先放的,agent 填表時照記;看板改答案只送 {refill:答案鍵},表單只有後台寫,#308)
      m=s[fid];
      if(!((m.form||{}).f||[]).some(function(x){return x.k==='bc_refix';}))bad.push('填好的表單上沒有檢查用的那一欄');
      await T.save([{refill:'bc_refix'}]);
      await T.resync();
      card=T.card(fid);
      if(!card||!/會自動照新答案重打/.test(card.textContent))bad.push('答案改過,卡上沒寫會自動重打('+(card?card.textContent.replace(/\s+/g,' ').slice(-120):'找不到卡')+')');
      if([].slice.call(document.querySelectorAll('[data-todogo]')).some(function(x){return x.getAttribute('data-todogo')===fid;}))
        bad.push('會自動重打的卡還列在要你處理的');
      var fx=await T.until(async function(){s=await T.state(); m=s[fid]||{};
        return m.app==='sent'||((m.apply||{}).stage==='fix')&&!((m.form||{}).f||[]).some(function(x){return x.refill;});},20000);
      if(m.app==='sent'){bad.push('重打之後自己送出了'); fx=false;}
      if(!fx)bad.push('答案改過之後沒有自己重打(apply.stage='+((m.apply||{}).stage)+')');
      // 核准之後改語言:舊核准須撤銷,自動流程才能照新的履歷檔重填,之後仍要重新核准。
      if(fx){
        await T.until(async function(){s=await T.state(); m=s[fid]||{}; return m.ds==='parked';},15000);
        // 先挑一份履歷(沒挑的話換語言也不會換到要寄的檔案):換了檔,自動流程會先重填一次,等它停著等你
        card=T.card(fid); var rz=card&&card.querySelector('.vd-b[data-vd]:not(.on):not([disabled])');
        if(rz){rz.click(); await T.idle();
          await T.until(async function(){s=await T.state(); m=s[fid]||{}; return m.ds==='parked'&&m.resume_id;},25000);}
        // agent 那一輪還在跑(頁面還沒拿到它結束)時換語言的按鈕是停用的:等它停用解除,再確認、馬上換
        // (確認之後 8 秒後台就會送出,換語言要在那之前)
        var other=await T.until(async function(){await T.resync(); card=T.card(fid);
          return card&&card.querySelector('.vd-b.lg:not(.on):not([disabled])');},15000);
        if(!other)bad.push('找不到可切換的語言');
        else{
          await T.ds(fid,[['confirm',{}]]); await T.resync();
          T.press('.vd-b.lg:not(.on):not([disabled])',T.card(fid));   // 要寄的檔案當下問後台,回來後真的變了才送換檔事件:等它存進去
          await T.until(async function(){await T.idle(); s=await T.state(); m=s[fid]||{}; return !m.approve&&(m.apply||{}).stale;},10000);
          if(m.approve)bad.push('換語言後仍沿用舊核准');
          if(!(m.apply||{}).stale)bad.push('換語言後沒有標記舊上傳檔失效');
        }
      }
      } finally {
""" + FLOW_OFF_JS + r"""
      }
      return bad.join('；');
    """,
    'flow_on', {'fresh_page': True},
))


def reply_retry_on(board):
    """每天自動查應徵進度開著(時間設 23:59,檢查中不會真的開跑),今天排程那一輪已經跑過、再試過 1 次。"""
    import board_doc as bd, datetime
    today = datetime.date.today().isoformat()
    before = {}

    def mut(fb):
        before['a'] = fb.get('__auto__')
        a = dict(fb.get('__auto__') or {'since': today + 'T00:00:00', 'skip': [], 'tried': [], 'seen': {}})
        a.update(replies_day=today, replies_retry={'day': today, 'n': 1})
        fb['__auto__'] = a
    bd.set_fb(mut, live=board, by='board_check')
    shot.flow(replies_at='23:59')
    return {'auto0': before['a'], 'today': today}


PRE['reply_retry_on'] = reply_retry_on
CHECKS.append((
    '已投出下游:排程的查應徵進度今天沒跑成,那一列照實寫幾點自動再試、第幾次;再試滿 3 次寫「不再試了、明天照排程」',
    r"""
      var of=window.fetch, fake=null, bad=[];
      window.fetch=function(u){var p=of.apply(this,arguments);
        if(fake&&String(u).indexOf('/api/rev')===0)return p.then(function(r){return r.json();}).then(function(v){
          v.replies=fake; return new Response(JSON.stringify(v),{status:200,headers:{'Content-Type':'application/json'}});});
        return p;};
      function bar(){return (document.getElementById('replybar')||{}).textContent||'';}
      try{
        document.querySelector('[data-tab="sent"]').click(); await T.idle();
        var now=Date.now()/1000, mid=new Date(); mid.setHours(0,0,1,0);
        fake={phase:'failed',running:false,msg:'甲 查回音 agent 沒完成',n:2,done:0,finished_at:Math.max(mid.getTime()/1000,now-3500)};
        if(!await T.until(function(){T.sync(); return bar().indexOf('甲 查回音')>=0;},6000))bad.push('那一列看不到沒跑成');
        else if(!/之後自動再試\(今天第 2\/3 次\)/.test(bar()))bad.push('沒寫幾點自動再試、第幾次:'+bar().slice(0,120));
        fake={phase:'died',running:false,n:2,done:0,t0:Math.max(mid.getTime()/1000,now-3500)};
        if(!await T.until(function(){T.sync(); return /停掉了/.test(bar());},6000))bad.push('那一列看不到停掉了');
        else if(!/自動再試/.test(bar()))bad.push('跑到一半死掉的沒寫會自動再試');
        fake={phase:'done',running:false,msg:'只查這張的結果',n:1,done:1,url:'x',finished_at:now,
          round:{phase:'failed',finished_at:Math.max(mid.getTime()/1000,now-3500)}};
        if(!await T.until(function(){T.sync(); return bar().indexOf('只查這張的結果')>=0;},6000))bad.push('單查一張跑完,那一列沒寫結果');
        else if(!/之後自動再試\(今天第 2\/3 次\)/.test(bar()))bad.push('單查一張跑成了,那一列就不講其他卡今天還會再試:'+bar().slice(0,120));
        fake={phase:'failed',running:false,msg:'只查這張沒成',n:1,done:0,url:'x',finished_at:now,round:{phase:'done',finished_at:now-60}};
        if(!await T.until(function(){T.sync(); return bar().indexOf('只查這張沒成')>=0;},6000))bad.push('單查一張沒跑成,那一列沒寫');
        else if(/自動再試/.test(bar()))bad.push('單查一張沒跑成,寫成整輪會自動再試:'+bar().slice(0,120));
        var st=await T.state(), a=JSON.parse(JSON.stringify(st.__auto__)); a.replies_retry={day:P.today,n:3};
        await T.put('__auto__',a);
        fake={phase:'failed',running:false,msg:'乙 查回音 agent 沒完成',n:2,done:0,finished_at:Math.max(mid.getTime()/1000,now-3500)};
        if(!await T.until(function(){T.sync(); return bar().indexOf('乙 查回音')>=0&&/不再試了/.test(bar());},6000))
          bad.push('再試滿 3 次沒寫「不再試了」:'+bar().slice(0,120));
        else if(/之後自動再試/.test(bar()))bad.push('再試滿 3 次還寫會自動再試');
      }finally{window.fetch=of;
        await T.put('__auto__',P.auto0);
""" + FLOW_OFF_JS + r"""
      }
      T.sync(); await T.idle(); document.querySelector('[data-tab="none"]').click();
      return bad.join('；');
    """,
    'reply_retry_on', {'fresh_page': True},
))


def like_prep_only(_board):
    """只開「👍 順手加入準備」,其他自動流程關著:卡會停在準備區,不會被假流程接走。"""
    shot.flow(like_to_prep=True)
    return {}


PRE['like_prep_only'] = like_prep_only
# 兩條連著跑,中間重新載入頁面(#72):「是 👍 順手加的」以前只記在頁面裡,重整後取消 👍 卡會卡在準備區。
CHECKS.append((
    '👍 順手加入準備:按 👍 進準備區,記在卡片標記裡',
    r"""
      document.querySelector('[data-tab="none"]').click(); await T.idle();
      var c=T.open(); if(!c)return '找不到卡';
      var fid=c.getAttribute('data-fid');
      T.mood(fid,'like'); await T.idle();
      var m=(await T.state())[fid]||{};
      sessionStorage.setItem('bc_likeprep',fid);
      if(m.app!=='prep')return '按 👍 沒有加入準備(app='+m.app+')';
      return '';
    """,
    'like_prep_only', {'fresh_page': True},
))
CHECKS.append((
    '👍 順手加入準備:重新整理後取消 👍,卡一起退出準備區',
    r"""
      var bad=[], fid=sessionStorage.getItem('bc_likeprep');
      try{
      if(!fid)return '上一條沒有留下卡';
      document.querySelector('[data-tab="prep"]').click(); await T.idle();
      document.querySelectorAll('#app .cohead').forEach(function(h){if(!h.parentNode.open)h.click();});
      if(!T.card(fid))return '重整後準備區找不到那張卡';
      T.mood(fid,'like'); await T.idle();
      var m=(await T.state())[fid]||{};
      if(m.app)bad.push('重整後取消 👍,卡還留在「'+m.app+'」');
      if(m.likeprep)bad.push('取消 👍 後標記沒清掉');
      } finally {
""" + FLOW_OFF_JS + r"""
      document.querySelector('[data-tab="none"]').click();
      }
      return bad.join('；');
    """,
    'no_setup', {'fresh_page': True, 'with_previous': True},   # 接著上一條按的 👍(同一組、照順序跑)
))


def risky_case(board):
    """一張待評估的卡標成原頁打不開(可能已關)。"""
    import board_doc as bd
    parsed = bd.load(board)
    fb, jobs = json.loads(parsed['fb']), parsed['data']['jobs']
    job = next(j for j in jobs if not (fb.get(j['id']) or {}).get('s') and not (fb.get(j['id']) or {}).get('app')
               and not (fb.get(j['id']) or {}).get('rm') and not j.get('bk'))

    def put(data, _fb):
        for j in data['jobs']:
            if j['id'] == job['id']:
                j['dead'] = True
    bd.set_data(put, live=board)
    return {'id': job['id']}


PRE['risky_case'] = risky_case
CHECKS.append((
    '待評估:可能已關的缺(原頁打不開、掛超過半年、死線已過)一次收進已移除,可以復原;一張一張看時排在最後',
    r"""
      var bad=[]; await T.resync();
      document.querySelector('[data-tab="none"]').click(); await T.idle();
      var b=document.querySelector('[data-riskrm]'); if(!b)return '待評估沒有「可能已關:收掉」';
      var days=document.querySelector('[data-riskdays]');
      if(!days)bad.push('可能已關預覽沒有天數設定');
      else{
        days.value='365'; days.dispatchEvent(new Event('change',{bubbles:true}));
        var saved=await T.until(async function(){var s=await fetch('/api/settings').then(function(r){return r.json();});
          return ((s.effective||{}).board||{}).risk_days===365;},8000);
        if(!saved)bad.push('改過的天數沒有存進使用者設定');
        days=document.querySelector('[data-riskdays]');
        if(days){days.value='180'; days.dispatchEvent(new Event('change',{bubbles:true}));
          await T.until(async function(){var s=await fetch('/api/settings').then(function(r){return r.json();});
            return ((s.effective||{}).board||{}).risk_days===180;},8000); await T.idle();}
      }
      if(matchMedia('(max-width:720px)').matches){
        var riskAction=document.querySelector('#pagehd .pg-act .rv-risk'), bulkSummary=document.querySelector('#pagehd .pg-act .bulkpv>summary');
        if(riskAction&&riskAction.getBoundingClientRect().height<44)bad.push('手機「移除可能已關」不到 44px');
        if(bulkSummary&&bulkSummary.getBoundingClientRect().height<44)bad.push('手機批次預覽不到 44px');}
      document.querySelector('[data-riskrm]').click(); await T.idle();
      var s=await T.state(); if(!(s[P.id]||{}).rm)bad.push('收掉之後那張沒有進已移除');
      var un=document.querySelector('#snack .snack-undo'); if(!un)bad.push('收掉之後沒有「復原」');
      else{un.click(); await T.idle(); s=await T.state(); if((s[P.id]||{}).rm)bad.push('按了復原,那張還在已移除');}
      document.querySelector('[data-rvstart]').click(); await T.idle();
      var last=null; for(var i=0;i<400;i++){var c=document.querySelector('#app .rv-card article'); if(!c)break; last=c.getAttribute('data-fid');
        document.querySelector('#app [data-rvgo="1"]').click(); await T.frame();}
      if(last!==P.id)bad.push('一張一張看時,可能已關的那張沒排在最後');
      document.querySelector('#app [data-rvexit]').click(); await T.idle();
      return bad.join('；');
    """,
    'risky_case', {'viewports': ['mobile', 'wide']},
))


LIST_CO = '清單範例公司'


def company_list_case(marks):
    """同一家(清單範例公司)的卡,每張一份標記(marks)。回 {'ids': [...]}。"""
    def pre(board):
        import board_doc as bd
        ids = [f'https://list.example/jobs/{i}' for i in range(len(marks))]

        def put(data, _fb):
            data['jobs'] = [j for j in data['jobs'] if j['id'] not in ids] + [
                {'id': u, 'target': f'清單職稱{i} · {LIST_CO}', 'title': f'清單職稱{i}', 'company': LIST_CO, 'cat': '其他', 'chan': '官方',
                 'ammo': '', 'note': '3', 'bk': False, 'dead': False, 'added': _days_ago(1), 'sum': {}}
                for i, u in enumerate(ids)]
        bd.set_data(put, live=board)
        bd.set_fb(lambda fb: fb.update(dict(zip(ids, copy.deepcopy(marks)))), live=board, by='board_check')
        return {'ids': ids}
    return pre


# 打開分頁和「清單範例公司」那一列,回那一列(.corow)
LIST_JS = r"""
  var row=function(){return [].slice.call(document.querySelectorAll('#app .corow')).filter(function(r){
    return (r.querySelector('.coname')||{}).textContent==='清單範例公司';})[0];};
  async function openList(tab){await T.resync(); T.press('#tabs [data-tab="'+tab+'"]'); await T.idle();
    var r=await T.until(row,8000); if(!r)throw new Error(tab+' 頁沒有「清單範例公司」那一列');
    if(!r.querySelector('.cogrp').open)r.querySelector('.cohead').click(); await T.idle(); return row();}
  var undo=async function(){var u=document.querySelector('#snack.on .snack-undo'); if(!u)return false; u.click(); await T.idle(); return true;};
"""
PRE['ready_sum_case'] = company_list_case([{'s': 'like', 'app': 'ready', 'resume_id': CHECK_RESUME, 'lang': 'zh'}])
CHECKS.append((
    '待你決定:主按鈕上面一行寫要寄哪份履歷、什麼語言,不用捲過按鈕才看得到(#641)',
    LIST_JS + r"""
      await openList('ready'); var c=T.card(P.ids[0]), s=c.querySelector('.tosend'), b=c.querySelector('[data-adv="ship"]');
      if(!s)return '主按鈕上面沒有「要寄」那一行';
      if(!/^要寄.*中文/.test(s.textContent.replace(/\s+/g,'')))return '那一行沒寫要寄哪一份:'+s.textContent;
      return s.getBoundingClientRect().bottom<=b.getBoundingClientRect().top?'':'「要寄」那一行排在主按鈕後面';
    """,
    'ready_sum_case', {'viewports': ['mobile', 'wide']},
))
PRE['sent_everywhere_case'] = company_list_case([
    {'s': 'like'}, *({'s': 'like', 'app': stage, 'resume_id': CHECK_RESUME, 'lang': 'zh'} for stage in ('prep', 'ready', 'ship'))])
CHECKS.append((
    '「我已在外部送出」每一階都在卡上的 ⋯ 裡,第一層不擺(#643)',
    LIST_JS + r"""
      var bad=[], tabs=['like','prep','ready','ship'];
      for(var i=0;i<tabs.length;i++){
        await openList(tabs[i]);
        var all=[].slice.call(T.card(P.ids[i]).querySelectorAll('button')).filter(function(b){
          return /我已在外部送出/.test(b.textContent)&&!b.closest('details.sentnow');});
        if(all.length!==1||!all[0].closest('.more-m'))bad.push(tabs[i]+':'+all.length+' 顆,'+(all[0]&&all[0].closest('.more-m')?'在 ⋯':'不在 ⋯'));}
      return bad.join('；');
    """,
    'sent_everywhere_case',
))
PRE['company_back_case'] = company_list_case([{'s': 'like', 'app': 'ready', 'rm': 1}, {'rm': '2026-01-02'}, {'s': 'like'}])
CHECKS.append((
    '已移除:公司列 ⋯ 的「這家全部放回」把那家移除的都放回原本的分頁,可以復原(#628)',
    LIST_JS + r"""
      var r=await openList('rm'), b=r.querySelector('.more [data-coback]'); if(!b)return '公司列 ⋯ 沒有「這家全部放回」';
      var tag=T.card(P.ids[0]).querySelector('.app-badge').textContent.trim();
      if(tag!=='待你決定')return '階段徽章不是分頁名,整句會把手機頁面撐寬:'+tag;
      if(b.textContent.indexOf('（2）')<0)return '張數不對:'+b.textContent;
      T.press('[data-coback]',r); await T.idle(); var s=await T.state(), bad=[];
      if((s[P.ids[0]]||{}).rm||(s[P.ids[1]]||{}).rm)bad.push('按了還留在已移除');
      if((s[P.ids[0]]||{}).app!=='ready')bad.push('放回後不在原本的階段');
      if(!await undo())bad.push('沒有復原'); else{s=await T.state(); if(!s[P.ids[0]].rm||s[P.ids[1]].rm!=='2026-01-02')bad.push('復原後沒回到已移除');}
      return bad.join('；');
    """,
    'company_back_case',
))
PRE['company_index_case'] = company_list_case([{'s': 'like'}] * 6)
CHECKS.append((
    '張數多的公司打開先有一份職稱清單,每個職稱都列、點了跳到那張卡(#626)',
    LIST_JS + r"""
      var r=await openList('like'), x=r.querySelector('details.coidx'); if(!x)return '6 張的公司打開沒有職稱清單';
      x.querySelector('summary').click(); await T.frame();
      var names=[].slice.call(x.querySelectorAll('[data-todogo]')).map(function(b){return b.textContent;}).sort();
      if(names.join('、')!=='清單職稱0、清單職稱1、清單職稱2、清單職稱3、清單職稱4、清單職稱5')return '職稱沒列齊:'+names.join('、');
      T.press('[data-todogo="'+P.ids[5]+'"]',x); await T.idle();
      var q=T.card(P.ids[5]).getBoundingClientRect(); return q.top<innerHeight&&q.bottom>0?'':'點了沒有跳到那張卡';
    """,
    'company_index_case', {'viewports': ['mobile', 'wide']},
))
PRE['like_bulk_case'] = company_list_case([{'s': 'like'}] * 3)
CHECKS.append((
    '喜歡:一顆鈕把勾著的全部送去準備履歷,取消勾的留著,可以復原(#631)',
    LIST_JS + r"""
      await openList('like'); var bad=[], b=document.querySelector('[data-likeprep]'); if(!b)return '喜歡頁沒有「送 N 張去準備履歷」';
      var box=document.querySelector('[data-bulkx="like"][value="'+P.ids[1]+'"]'); if(!box)return '看不到是哪幾張、不能取消勾選';
      if(!box.checked){box.click(); await T.frame();}     // 上一個尺寸取消勾過的還記著
      var n=+b.querySelector('.bulk-n').textContent; box.click(); await T.frame();
      if(+b.querySelector('.bulk-n').textContent!==n-1)bad.push('取消勾選後張數沒變');
      T.press('[data-likeprep]'); await T.idle(); var s=await T.state();
      if(s[P.ids[0]].app!=='prep'||s[P.ids[2]].app!=='prep')bad.push('勾著的沒有進準備履歷');
      if(s[P.ids[1]].app)bad.push('取消勾的也送出去了');
      if(!await undo())bad.push('沒有復原'); else{s=await T.state(); if(s[P.ids[0]].app||s[P.ids[0]].s!=='like')bad.push('復原後沒回到喜歡');}
      return bad.join('；');
    """,
    'like_bulk_case', {'viewports': ['mobile', 'wide']},
))
PRE['ghost_by_case'] = company_list_case([
    {'app': 'sent', 'ds': 'sent', 'sent_at': '2026-01-01', 'oc': 'ghost', 'oc_at': {'ghost': '2026-03-01'},
     'oc_auto': {'s': 'ghost', 'from': '', 'at': '2026-03-01', 'by': '送出 59 天沒有回音'}},
    {'app': 'sent', 'ds': 'sent', 'sent_at': '2026-01-01'}])
CHECKS.append((
    '沒下文:卡上分得出是查過沒回音記的,還是你自己按的(#644)',
    LIST_JS + r"""
      await T.resync(); T.press('#tabs [data-tab="sent"]'); await T.idle();
      [].slice.call(document.querySelectorAll('#app .cohead')).forEach(function(h){if(!h.parentNode.open)h.click();}); await T.idle();
      var st=function(i){return (T.card(P.ids[i]).querySelector('.oc-st')||{}).textContent||'';}, bad=[];
      if(st(0).indexOf('查過沒回音')<0)bad.push('程式記的沒寫是查過:'+st(0));
      var b=T.card(P.ids[1]).querySelector('[data-oc="ghost"]');
      if(b.textContent.trim()!=='當作沒下文')bad.push('按鈕看不出是自己當作:'+b.textContent);
      T.press('[data-oc="ghost"]',T.card(P.ids[1])); await T.idle();
      if(st(1).indexOf('你自己記成沒下文')<0)bad.push('自己按的沒寫是你記的:'+st(1));
      return bad.join('；');
    """,
    'ghost_by_case',
))
PRE['err_why_case'] = company_list_case([{'s': 'like'}, {'s': 'techerr'}])
CHECKS.append((
    '出錯了:卡上寫哪天標的、選得了哪裡錯,頁首數得出各種幾張,公司列寫在職稱前面(#627、#688)',
    LIST_JS + r"""
      var r=await openList('like'), bad=[]; T.press('[data-err]',T.card(P.ids[0])); await T.idle();
      await openList('techerr'); var txt=function(i){return T.card(P.ids[i]).querySelector('.stage-row.sub').textContent;}, d=new Date();
      if(txt(0).indexOf('你 '+(d.getMonth()+1)+'/'+d.getDate()+' 標的')<0)bad.push('沒寫哪天標的:'+txt(0));
      if(txt(1).indexOf('沒記哪天標的')<0)bad.push('以前標的沒照實寫:'+txt(1));
      T.press('[data-errwhy="other"]',T.card(P.ids[0])); await T.idle();
      if(!/指到別的缺 1 張、還沒選 \d+ 張/.test(document.querySelector('#app .applyempty').textContent))bad.push('頁首沒數各種幾張');
      if(row().querySelector('.cotitles').textContent.indexOf('指到別的缺:清單職稱0')<0)bad.push('公司列沒寫哪裡錯');
      T.press('[data-errback]',T.card(P.ids[0])); await T.idle(); var f=(await T.state())[P.ids[0]];
      if(f.err||f.err_at||f.s!=='like')bad.push('放回原處後還留著出錯的紀錄:'+JSON.stringify(f));
      return bad.join('；');
    """,
    'err_why_case', {'viewports': ['mobile', 'wide']},
))


FILES_PROBLEM = '要寄的檔案還沒做好、還沒驗收'     # board_status 寫進驗收的 ship.check 原句


def files_case(stage):
    """一張待你決定/可投遞的卡,投遞前驗收(board_status --write)查到它要寄的檔案有問題。"""
    def seed(board):
        import board_doc as bd
        import board_status
        job = bd.load(board)['data']['jobs'][12]

        def put_fb(fb):
            fb.setdefault(job['id'], {})['app'] = stage
            fb[job['id']].pop('rm', None)
        bd.set_fb(put_fb, live=board, by='board_check')
        bd.set_data(lambda d, _fb: d.__setitem__('status', {
            'schema_version': board_status.SCHEMA_VERSION, 'at': '2026-01-01 00:00',
            'issues': [{'jid': job['id'], 't': 'x', 'stage': stage, 'kind': 'files', 'msg': FILES_PROBLEM}]}), live=board)
        return {'id': job['id'], 'why': FILES_PROBLEM}
    return seed


PRE['files_ship_case'] = files_case('ship')
PRE['files_ready_case'] = files_case('ready')
CHECKS.append((
    '待你決定:主數字寫可以送的張數,先不送的收成清單最後一個開合、一張一行寫原因',
    r"""
      var bad=[]; await T.resync();
      document.querySelector('[data-tab="ready"]').click(); await T.idle();
      var n=(document.querySelector('#app .applyhd .n')||{}).textContent||'', bn=+((document.querySelector('#readybar [data-bulkn]')||{}).textContent||-1);
      var m=/^(\d+) 張可以送 · 共 (\d+)$/.exec(n.trim());
      if(!m)bad.push('標題沒寫「N 張可以送 · 共 M」:'+n);
      else if(+m[1]!==bn||+m[2]!==+m[1]+1)bad.push('標題寫 '+n+',送出鈕寫 '+bn+' 張,先不送的是 1 張');
      var f=document.querySelector('#app details[data-fold="st:ready"]');
      if(!f)bad.push('沒有「先不送」那個開合');
      else{
        var last=[...document.querySelectorAll('#app .applygrp > *')].pop();
        if(last!==f)bad.push('「先不送」不在清單最後');
        var sm=f.querySelector('summary').textContent;
        if(sm.indexOf('1 張先不送')<0||sm.indexOf('1 張沒過驗收')<0)bad.push('開合標題沒寫「1 張先不送:1 張沒過驗收」:'+sm);
        f.querySelector('summary').click(); await T.idle();
        // 打開分段:「沒過驗收」那一段一張一行、寫驗收的原句,卡名點得到、跳到那張卡
        var sec=[...f.querySelectorAll('.held-sec')].filter(function(x){return /^沒過驗收/.test(x.querySelector('.held-t').textContent.trim());})[0];
        var li=sec?sec.querySelectorAll('li'):[];
        if(li.length!==1)bad.push('打開沒有「沒過驗收」那一段、一張一行');
        else{if((li[0].querySelector('em')||{}).textContent!==P.why)bad.push('那一行沒寫驗收的原句:'+li[0].textContent);
          T.press('[data-todogo]',li[0]); await T.idle();
          var cd=document.querySelector('#app article[data-fid="'+CSS.escape(P.id)+'"]');
          if(!cd||!cd.getClientRects().length)bad.push('點「沒過驗收」那一行的卡名沒有跳到那張卡');}}
      document.querySelector('[data-tab="none"]').click(); await T.idle();
      return bad.join('；');
    """,
    'files_ready_case',
))
CHECKS.append((
    '待你決定:主按鈕旁那行接一句「其餘 N 張先不送(原因計數)」,點了捲到清單末端那段說明並展開,說明只有一份',
    r"""
      var bad=[]; await T.resync();
      document.querySelector('[data-tab="ready"]').click(); await T.idle();
      var f=document.querySelector('#app details[data-fold="st:ready"]');
      if(!f){document.querySelector('[data-tab="none"]').click(); return '沒有「先不送」那個開合';}
      var m=/^(\d+) 張先不送:(.+)$/.exec(f.querySelector('summary').textContent.split(' ')[0].trim());
      var g=document.querySelector('#readybar [data-heldgo]');
      if(!g){document.querySelector('[data-tab="none"]').click(); return '主按鈕旁那行後面沒有「其餘 N 張先不送(…)」';}
      var want=m?'其餘 '+m[1]+' 張先不送('+m[2]+')':'';
      if(g.textContent.trim()!==want)bad.push('主按鈕旁寫「'+g.textContent.trim()+'」,清單末端那段寫「'+want+'」');
      if(document.querySelectorAll('#app .held-sec').length!==f.querySelectorAll('.held-sec').length||document.querySelector('#readybar .held-sec, #readybar [data-todogo]'))
        bad.push('先不送的說明在上面又抄了一份');
      window.scrollTo(0,0); await T.frame();
      T.press('#readybar [data-heldgo]'); await T.idle(); await T.frame();
      f=document.querySelector('#app details[data-fold="st:ready"]');
      var r=f.querySelector('summary').getBoundingClientRect(), tb=document.querySelector('#tabs').getBoundingClientRect(), top=tb.width<innerWidth/2?0:tb.bottom;   // 桌機分頁在左邊側欄,不擋上面
      if(!f.open)bad.push('點了那一句,清單末端那段說明沒展開');
      if(r.top<top-1||r.bottom>innerHeight+1)bad.push('點了那一句,清單末端那段說明的標題不在畫面上(top '+Math.round(r.top)+'、分頁列底 '+Math.round(top)+'、視窗高 '+innerHeight+')');
      if(f.open){f.querySelector('summary').click(); await T.idle();}
      document.querySelector('[data-tab="none"]').click(); await T.idle();
      return bad.join('；');
    """,
    # 前一條點卡名捲走了、開合也開著:重載頁面,從頁頂開始
    'files_ready_case', {'viewports': ['wide', 'mobile'], 'fresh_page': True},
))
CHECKS.append((
    '準備履歷:自動準備沒開時,同一行「打開自動準備」按了就打開設定、這一頁等著的卡也交給它',
    r"""
      var bad=[];
      try{
        await T.resync(); document.querySelector('[data-tab="prep"]').click(); await T.idle();
        T.press('#app [data-autoprep]');
        var on=await T.until(async function(){var c=await fetch('/api/settings').then(function(r){return r.json();});
          return ((c.settings||{}).flow||{}).auto_prep===true;},10000);
        if(!on)bad.push('按了「打開自動準備」,設定裡自動準備還是關的');
        if(!await T.until(function(){return /自動準備打開了/.test(T.snack());},10000))bad.push('按了之後沒說打開了');
        if(!/這 \d+ 張也交給它/.test(T.snack()))bad.push('打開之後沒有把這一頁等著的卡交給自動:'+T.snack());
        await T.idle();
        if(document.querySelector('#app [data-autoprep]'))bad.push('打開之後「打開自動準備」還在');
      }finally{""" + FLOW_OFF_JS + PREP_STOP_JS + r"""}
      return bad.join('；');
    """,
    'no_setup', {'fresh_page': True},
))
def claimed_closed_case(board):
    """一張待你決定的卡,找缺 agent 交的招募狀態說職缺關了(程式沒核對到,附它引的頁面原文)。"""
    import board_doc as bd
    url = 'https://board-check.example/jobs/claimed-closed'
    status = {'claim': '已關閉', 'raw': 'This position has been filled', 'state': '沒核對到',
              'marks': [{'source': 'agent 說的', 'text': 'agent 說「已關閉」'}]}
    card = {'id': url, 'target': 'Platform Engineer · Board Check Closed', 'title': 'Platform Engineer',
            'company': 'Board Check Closed', 'cat': '其他', 'chan': '官方', 'note': '4', 'ammo': '', 'bk': False,
            'dead': False, 'added': time.strftime('%Y-%m-%d'),
            'src': {'fit': 4, 'mode': 'dir', 'site': 'board-check.example',
                    'verification': {'state': 'review', 'fields': {'status': status}}}}
    bd.set_data(lambda data, _fb: data.setdefault('jobs', []).append(card), live=board)
    bd.set_fb(lambda fb: fb.update({url: {'app': 'ready'}}), live=board, by='board_check')
    return {'id': url, 'mark': status['marks'][0]['text'], 'raw': status['raw']}


PRE['claimed_closed_case'] = claimed_closed_case
CHECKS.append((
    '待你決定:找缺 agent 說職缺關了,卡上標 agent 說的、看證據裡照它的話附頁面原文;不擋、由你決定',
    r"""
      var bad=[]; await T.resync();
      document.querySelector('[data-tab="ready"]').click(); await T.idle();
      [].slice.call(document.querySelectorAll('#app .cogrp')).forEach(function(d){if(!d.open)d.querySelector('summary').click();});
      await T.idle();
      var c=T.card(P.id); if(!c){document.querySelector('[data-tab="none"]').click(); return '待你決定頁找不到那張卡';}
      // 第一層是來源標籤計數,每一欄在「看證據」裡:欄名旁掛 agent 說的(#807 第 1 點)
      var ev=c.querySelector('.verification-note details.ev-fold');
      if(!ev||!ev.querySelector('summary .src-tag[data-src="agent 說的"]'))bad.push('核對不了那一塊第一層沒有「agent 說的」標籤計數');
      var rows=[].slice.call(c.querySelectorAll('.verification-note .ev-fold > div')).filter(function(d){
        var h=d.querySelector('strong'); return !!h&&/^招募狀態/.test(h.textContent)&&!!h.querySelector('.src-tag[data-src="agent 說的"]');});
      if(rows.length!==1)bad.push('看證據裡沒有標 agent 說的「招募狀態」那一項');
      else{var said=[].slice.call(rows[0].children).slice(1).map(function(d){return d.textContent;});
        if(said[0]!==P.mark)bad.push('沒照 agent 的話標明是它說的:'+said[0]);
        if(said[1]!=='程式讀到：'+P.raw)bad.push('沒附頁面原文:'+said[1]);}
      if(c.querySelector('.stage-blocked'))bad.push('agent 說關了就把卡擋住了');
      if(!c.querySelector('[data-adv="ship"]'))bad.push('卡上沒有「可以投了」讓你自己決定');
      document.querySelector('[data-tab="none"]').click(); await T.idle();
      return bad.join('；');
    """,
    'claimed_closed_case',
))
CHECKS.append((
    '可投遞:頁首說幾張沒過驗收、原因在卡上,那幾張卡上真的寫了原因,也按不了確認送出',
    r"""
      var bad=[]; await T.resync();
      document.querySelector('[data-tab="ship"]').click(); await T.idle();
      [].slice.call(document.querySelectorAll('#app .cogrp')).forEach(function(d){if(!d.open)d.querySelector('summary').click();});
      await T.idle();
      var txt=document.getElementById('app').textContent, held=+((txt.match(/(\d+) 張(沒過驗收|還不能往下走)/)||[])[1]||0);
      if(held!==1)bad.push('頁首寫 '+held+' 張擋住,實際 1 張');
      var c=T.card(P.id);
      if(!c)bad.push('找不到那張沒過驗收的卡');
      else{if(c.textContent.indexOf(P.why)<0)bad.push('頁首說原因寫在卡上,卡上卻沒寫');
        var ab=c.querySelector('[data-approve]'); if(ab&&!ab.disabled)bad.push('驗收沒過的卡還按得了確認送出');}
      document.querySelector('[data-tab="none"]').click(); await T.idle();
      return bad.join('；');
    """,
    'files_ship_case',
))


def attachment_preview_case(board):
    """示範資料沒有履歷和附件:透過設定 API 放一份假履歷、一份假附件(PDF),一張待你決定的卡指定用那份履歷
    (沒挑履歷的卡不列附件),頁面重新載入後卡上才會出現附件 pill。原本的設定回傳給檢查自己還原。"""
    settings = sandbox('/api/settings', timeout=60)['settings']
    original = copy.deepcopy(settings)
    for rel in ('resume/bc-rz.pdf', 'resume/bc-att.pdf'):
        sandbox('/api/file?path=' + rel, b'%PDF-1.4\n%%EOF\n', method='PUT', headers={'User-Agent': 'board-check'},
                timeout=60, raw=True)
    resume = settings.setdefault('resume', {})
    lang = (resume.get('langs') or ['zh'])[0]
    resume['resumes'] = [{'id': 'bc-rz', 'name': '檢查履歷', 'enabled': True, 'files': {lang: 'resume/bc-rz.pdf'}}]
    resume['attachments'] = [{'id': 'bc-att', 'name': '檢查附件', 'enabled': True, 'files': {lang: 'resume/bc-att.pdf'}}]
    sandbox('/api/settings', {'settings': settings}, timeout=60)
    import board_doc as bd
    card = _ready_cards(board, 1)[0]
    bd.set_fb(lambda f: f[card].update(resume_id='bc-rz', lang=lang), live=board, by='board_check')
    return {'original': original}


PRE['attachment_preview_case'] = attachment_preview_case
CHECKS.append((
    '卡片上的附件點了在看板裡彈窗看,不另開分頁',
    r"""
      var bad=[], pill=null;
      for(var t of ['ready','ship']){
        document.querySelector('[data-tab="'+t+'"]').click(); await T.idle();
        document.querySelectorAll('#app details.cogrp').forEach(function(d){d.open=true;}); await T.idle();
        pill=document.querySelector('#app .att-pill.att-preview'); if(pill)break;}
      if(!pill)bad.push('待你決定、可投遞都找不到可預覽的附件');
      else{
        if(pill.getAttribute('target')==='_blank')bad.push('附件還是另開分頁的連結');
        pill.click();
        var ov=document.getElementById('rzmodal');
        if(!ov||ov.style.display!=='flex'||!ov.querySelector('.rzm-pg,.rzm-pdf'))bad.push('點附件沒有在看板裡彈出預覽');
        await T.idle();
        if(ov&&ov.style.display==='flex')ov.querySelector('.rzm-x').click();
        else if(!/還沒有 PDF 預覽/.test(T.snack()))bad.push('附件預覽讀不到,沒有說一聲');}
      await fetch('/api/settings',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({settings:P.original})});
      document.querySelector('[data-tab="none"]').click(); await T.idle();
      return bad.join('；');
    """,
    'attachment_preview_case', {'fresh_page': True},
))











# ---- 已投出之後(查應徵進度、結果、沒下文、再投一次、退回):每條都拿示範看板上那張還在等回音的已投出卡來做,
# 做完放回原樣(後面還有檢查要用它)。
DOWN: dict = {}


def _down(board, fn=None):
    """那張卡第一次看到時的樣子記著;fn(fb, id) 從原樣開始改,回 {id, orig} 給檢查最後放回去。"""
    import board_doc as bd
    if 'id' not in DOWN:
        p = bd.load(board)
        fb = json.loads(p['fb'])
        job = next(j for j in p['data']['jobs']
                   if (fb.get(j['id']) or {}).get('app') == 'sent' and not fb[j['id']].get('oc'))
        DOWN.update(id=job['id'], job=job, orig=fb[job['id']])
    jid = DOWN['id']
    if fn:
        def mut(fb):
            fb[jid] = copy.deepcopy(DOWN['orig'])
            fn(fb, jid)
        bd.set_fb(mut, live=board, by='board_check')
    return {'id': jid, 'orig': DOWN['orig']}


def _days_ago(n):
    import datetime
    return (datetime.date.today() - datetime.timedelta(days=n)).isoformat()


def _reply_round(m, jid, today, found=()):
    """照查應徵進度這一輪查過、核對過 found 那幾則的改卡(progress._outcome、_ghost);回這一輪改了狀態的卡。"""
    import progress as rr
    result = {'moved': 0}
    m.setdefault('replies', {'items': []})['items'].extend(found)
    rr._outcome(m, list(found), {item['id']: today for item in found}, today, result)
    rr._ghost(m, True, today, result)
    return [jid] if result['moved'] else []


def _reply(kind, snippet, link):
    return {'id': f'board-check-{kind}', 'src': '信箱', 'date': _days_ago(0), 'kind': kind, 'link': link,
            'subject': snippet, 'quote': snippet, 'snippet': snippet}


def down_auto_ghost(board):
    import progress as rr

    def fn(fb, jid):
        fb[jid]['sent_at'] = _days_ago(rr.ghost_days() + 17)
        fb[jid].pop('replies', None)
        _reply_round(fb[jid], jid, _days_ago(0))
    return dict(_down(board, fn), by=f'送出 {rr.ghost_days() + 17} 天沒有回音')


def down_next_round(board):
    """再跑一輪查應徵進度的「沒下文」那一步(這張本輪查過、還是沒回音)。"""
    import board_doc as bd
    got = []
    jid = _down(board)['id']
    bd.set_fb(lambda fb: got.extend(_reply_round(fb[jid], jid, _days_ago(0))), live=board, by='board_check')
    return dict(_down(board), ghosted=got)


def down_ghost_then_interview(board):
    import progress as rr

    def fn(fb, jid):
        fb[jid]['sent_at'] = _days_ago(rr.ghost_days() + 20)
        fb[jid].pop('replies', None)
        _reply_round(fb[jid], jid, _days_ago(10))
        _reply_round(fb[jid], jid, _days_ago(0),
                     [_reply('interview', '面試邀請(檢查用)', 'https://mail.example/board-check-iv')])
    return dict(_down(board, fn), ghostAt=_days_ago(10))


def down_sent_with(board):
    def fn(fb, jid):
        version = 'zh-' + CHECK_RESUME
        fb[jid].update(sent_v=version, sent_att=['檢查用.pdf'])
        fb[jid]['replies'] = {'at': _days_ago(0), 'items': [], 'resume': {
            'v': version, 'quote': '應徵履歷:中文版(檢查用)', 'src': 'jobs.example',
            'link': 'https://jobs.example/applications', 'at': _days_ago(0)}}
    return _down(board, fn)


def down_reject_without_subject(board):
    def fn(fb, jid):
        fb[jid].pop('replies', None)
        _reply_round(fb[jid], jid, _days_ago(0),
                     [dict(_reply('reject', 'Unfortunately we moved on(檢查用)', 'https://mail.example/board-check-rej'),
                           subject='')])
    return _down(board, fn)


def down_maybe_letter(board):
    """同一封拒絕信也對到另一張卡(#289 決定 1):用 progress 的改卡規則走一遍,不自動改。"""
    other = 'https://example.test/board-check-other-card'

    def fn(fb, jid):
        fb[jid].pop('replies', None)
        letter = dict(_reply('reject', '很遺憾(檢查用)', 'https://mail.example/thread/bcmaybe1'),
                      source_type='email', maybe=[other])      # 查應徵進度寫進卡的樣子:同一封也對到 other
        _reply_round(fb[jid], jid, _days_ago(0), found=[letter])
    return dict(_down(board, fn), other=other)


def down_ended_with_todo(board):
    def fn(fb, jid):
        fb[jid].update(oc='rej', oc_at={'rej': _days_ago(0)}, replies={'items': [
            {'id': 'bc-iv', 'src': '信箱', 'date': _days_ago(3), 'kind': 'interview',
             'snippet': '線上測驗邀請(檢查用)', 'todo': '完成線上測驗(檢查用)'},
            {'id': 'bc-rej', 'src': '信箱', 'date': _days_ago(0), 'kind': 'reject', 'snippet': '很遺憾(檢查用)'}]})
    return _down(board, fn)


def down_waiting_with_replies(board):
    def fn(fb, jid):
        fb[jid].update(replies={'at': _days_ago(1), 'items': [
            {'id': 'bc-ok', 'src': '信箱', 'date': _days_ago(2), 'kind': 'confirm', 'snippet': '已收到申請(檢查用)'}]},
            ev='送出頁是目前唯一證據(檢查用)', ghost_no=1)
    return _down(board, fn)


def down_ghost_he_undid_before(board):
    def fn(fb, jid):
        fb[jid].update(oc='ghost', oc_at={'ghost': _days_ago(0)}, ghost_no=1)
    return _down(board, fn)


PRE.update(down_auto_ghost=down_auto_ghost, down_next_round=down_next_round,
           down_ghost_then_interview=down_ghost_then_interview, down_sent_with=down_sent_with,
           down_reject_without_subject=down_reject_without_subject, down_ended_with_todo=down_ended_with_todo,
           down_maybe_letter=down_maybe_letter,
           down_waiting_with_replies=down_waiting_with_replies, down_ghost_he_undid_before=down_ghost_he_undid_before)


def ended_interview_tab_case(board):
    import board_doc as bd
    import interview_bank as ib

    data = bd.load(board)['data']
    job = next(j for j in reversed(data['jobs']) if str(j.get('id', '')).startswith('http'))
    jid, qid = job['id'], 'bc_ended_interview_tab'
    bank = ib.apply({}, 'put', {'id': qid, 't': '獨立檢查面試題', 'cat': '其他', 'stage': 'todo'})
    bank = ib.apply(bank, 'link', {'src': 'me'}, item_id=qid, job=jid, kind='asked')

    def reset(fb):
        for item in data['jobs']:
            fb[item['id']] = {}
        fb[jid] = {'app': 'sent', 'oc': 'rej', 'oc_at': {'rej': _days_ago(1)}}

    bd.set_fb(reset, live=board, by='board_check')
    bd.set_data(lambda d, _fb: d.__setitem__('bank', bank), live=board)
    return {'id': jid}


def interview_bank_case(board):
    # 一場面試、題庫一題定案的原題(一句話版本 + 完整版)和它的兩題追問(一題定案、一題還沒)
    import board_doc as bd
    import interview_bank as ib

    data = bd.load(board)['data']
    jid = next(j for j in reversed(data['jobs']) if str(j.get('id', '')).startswith('http'))['id']
    full = '字' * 45     # 加一句話共 48 字 = 11.4 秒;分隔線也算進去就會變 12
    bank = {}
    for form in ({'id': 'bc_iv_top', 't': '原題', 'stage': 'ok', 'script': '一句話' + '\n\n---\n\n' + full},
                 {'id': 'bc_iv_k1', 't': '追問一', 'parent': 'bc_iv_top', 'stage': 'ok', 'script': '答'},
                 {'id': 'bc_iv_k2', 't': '追問二', 'parent': 'bc_iv_top', 'stage': 'wip', 'script': '答'}):
        bank = ib.apply(bank, 'put', dict(form, cat='其他'))

    def mark(fb):
        for item in data['jobs']:
            fb[item['id']] = {}
        fb[jid] = {'app': 'sent', 'oc': 'iv', 'oc_at': {'iv': _days_ago(1)}}

    bd.set_fb(mark, live=board, by='board_check')
    bd.set_data(lambda d, _fb: d.__setitem__('bank', bank), live=board)
    return {'id': jid}


PRE['interview_bank_case'] = interview_bank_case
_IV_OPEN = r"""
      var bad=[]; document.querySelector('#tabs [data-tab="iv"]').click(); await T.idle();
      var tabIv=document.querySelector('#app [data-ivview="iv"]'); tabIv.click(); await T.idle();
"""
CHECKS.append((
    '面試:從題庫加題看得到追問定案幾題,勾原題就連追問一起加,可以個別取消',
    _IV_OPEN + r"""
      document.querySelector('#app .iv-jrow[data-ivopen="'+P.id+'"]').click(); await T.idle();
      document.querySelector('#app [data-ivpick]').click(); await T.idle();
      var box=function(q){return document.querySelector('#rzmodal [data-ivpkq="'+q+'"]');}, on=function(){return ['top','k1','k2'].filter(function(k){return box('bc_iv_'+k).checked;}).join();};
      var row=box('bc_iv_top').closest('.iv-pkrow').textContent;
      if(row.indexOf('追問 2 · 1 題還沒定案')<0)bad.push('選題框那一行看不出追問定案了沒:'+row);
      box('bc_iv_top').click(); await T.until(function(){return on()==='top,k1,k2';},5000);
      if(on()!=='top,k1,k2')bad.push('勾原題,勾起來的是 '+on());
      box('bc_iv_k1').click(); await T.until(function(){return document.querySelectorAll('#app details.ivrow').length===2;},5000);
      if(on()!=='top,k2')bad.push('個別取消一題追問後勾著的是 '+on());
      box('bc_iv_top').click(); await T.until(function(){return !on();},5000);
      if(on())bad.push('取消原題後還勾著 '+on());
      document.querySelector('#rzmodal .rzm-x').click(); await T.idle();
      return bad.join('；');
    """,
    'interview_bank_case', {'fresh_page': True},
))
CHECKS.append((
    '面試題庫復原:刪掉題目按復原、取消勾選再勾回,這場的逐字稿、理由和追問都回得來',
    _IV_OPEN + r'''
      var Q='bc_iv_top', api=function(b){return fetch('/api/bank',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(b)}).then(function(r){return r.json();});};
      var form=function(){return fetch('/api/bank/form?id='+Q+'&job='+encodeURIComponent(P.id)).then(function(r){return r.json();}).then(function(d){return d.form;});};
      await api({op:'link',id:Q,job:P.id,kind:'prep',item:{why:'這場想練',kids:true}});
      await api({op:'variant',id:Q,job:P.id,kind:true,item:Object.assign(await form(),{script:'只有這場的稿'})});
      var lost=async function(when){var f=await form(), links=(await api({op:'share',id:Q,kind:false})).bank.links[P.id]||{};
        var kid=(await fetch('/api/bank/form?id=bc_iv_k1').then(function(r){return r.json();})).form.parent;
        if(!f||f.script!=='只有這場的稿'||(links[Q]||{}).why!=='這場想練'||!links.bc_iv_k1||kid!==Q)bad.push(when+',這場的資料沒有全部回來:'+JSON.stringify([f&&f.script,links,kid]));};
      document.querySelector('#app .iv-jrow[data-ivopen="'+P.id+'"]').click(); await T.idle();
      document.querySelector('#app [data-ivpick]').click(); await T.idle();
      var box=function(){return document.querySelector('#rzmodal [data-ivpkq="'+Q+'"]:not(:disabled)');};
      if(!box().checked){box().click(); await T.until(function(){return box()&&box().checked;},5000);}   // 畫面還不知道上面直接寫進去的
      box().click(); await T.until(function(){return box()&&!box().checked;},5000);
      box().click(); await T.until(function(){return box()&&box().checked;},5000);
      await lost('取消勾選再勾回');
      document.querySelector('#rzmodal .rzm-x').click(); await T.idle();
      document.querySelector('#app [data-ivedit="'+Q+'"]').click(); await T.until(function(){return document.querySelector('#rzmodal [data-ivedel]');},5000);
      document.querySelector('#rzmodal [data-ivedel]').click();
      await T.until(function(){return !document.querySelector('#app details.ivrow[data-iv="'+Q+'"]');},5000);
      document.querySelector('#snack.on .snack-undo').click();
      await T.until(function(){return document.querySelector('#app details.ivrow[data-iv="'+Q+'"]');},5000);
      await lost('刪掉再復原');
      return bad.join('；');
    ''',
    'interview_bank_case', {'fresh_page': True},
))
CHECKS.append((
    '面試:逐字稿的一句話版本和完整版中間是一條線,線不算進朗讀時間、大字讀稿看不到',
    _IV_OPEN + r"""
      document.querySelector('#app [data-ivview="bank"]').click(); await T.idle();
      var row=document.querySelector('#app details.ivrow[data-iv="bc_iv_top"]'), st=row.closest('details.ivstage');
      if(!st.open){st.querySelector('summary').click(); await T.idle();} row.querySelector('summary').click(); await T.idle();
      var say=row.querySelector('.iv-say'), line=say.querySelector('[role="separator"]');
      if(!line||!line.offsetWidth||getComputedStyle(line).borderTopStyle!=='solid')bad.push('一句話和完整版中間沒有線');
      if(/[─-]{3}/.test(say.textContent))bad.push('分隔記號還是當成字顯示');
      var d=row.querySelector('[data-ivdur]').textContent; if(d!=='≈0:11')bad.push('48 個字估成 '+d+',分隔線算進去了');
      row.querySelector('[data-ivread]').click(); await T.idle();
      var big=document.querySelector('#rzmodal .rd-doc'), bl=big.querySelector('[role="separator"]');
      if(/[─-]{3}/.test(big.textContent)||(bl&&getComputedStyle(bl).borderTopColor!=='rgba(0, 0, 0, 0)'))bad.push('大字讀稿看得到分隔線');
      document.querySelector('#rzmodal .rzm-x').click(); await T.idle();
      return bad.join('；');
    """,
    'interview_bank_case', {'fresh_page': True},
))


PRE['ended_interview_tab_case'] = ended_interview_tab_case
CHECKS.append((
    '面試:已結束且仍有題目的場次,籤數等於列數且詳細頁可開',
    r"""
      var id=P.id, bad=[], tab=document.querySelector('#tabs [data-tab="iv"]');
      if(!tab||!tab.querySelector('.n'))return '沒有面試分頁籤數';
      tab.click(); await T.idle();
      var tabIv=document.querySelector('#app [data-ivview="iv"]'); if(tabIv){tabIv.click(); await T.idle();}
      var fold=document.querySelector('#app details[data-fold="ivended"]');
      if(!fold)return '沒有「已結束的面試」那一折';
      if(!fold.open){fold.querySelector('summary').click(); await T.idle();}
      var rows=[...document.querySelectorAll('#app .iv-jrow')];
      var count=parseInt((tab.querySelector('.n')||{}).textContent||'-1',10);
      var innerCount=parseInt((tabIv&&tabIv.querySelector('b')||{}).textContent||'-1',10);
      if(fold.textContent.indexOf('不用再準備')<0)bad.push('「已結束的面試」沒講還要不要準備');
      if(rows.length!==1)bad.push('獨立情境應畫 1 場,實際 '+rows.length+' 場');
      if(count!==rows.length)bad.push('籤上 '+count+' 張,畫出 '+rows.length+' 張');
      if(innerCount!==rows.length)bad.push('面試切換籤上 '+innerCount+' 張,畫出 '+rows.length+' 張');
      var row=rows.find(function(r){return r.getAttribute('data-ivopen')===id;});
      if(!row)bad.push('已結束場次 '+id+' 沒有畫成一列(目前: '+rows.map(function(r){return r.getAttribute('data-ivopen');}).join('、')+
        '; 標記: '+JSON.stringify((await T.state())[id]||{})+')');
      else{
        row.click(); await T.idle();
        if(!document.querySelector('#app .iv-ptitle')||!document.querySelector('#app .iv-job'))
          bad.push('點開已結束場次沒有詳細頁');
      }
      return bad.join('；');
    """,
    'ended_interview_tab_case',
    {'fresh_page': True},
))

# 每條開頭:切到已投出、所有公司展開;結尾:那張卡放回原樣(跟「結果往前走…」那條同一個做法)
DOWN_JS = r"""
  async function sentTab(){await T.resync(); document.querySelector('[data-tab="sent"]').click(); await T.idle();
    [].slice.call(document.querySelectorAll('#app .cohead')).forEach(function(h){if(!h.parentNode.open)h.click();});
    await T.idle();}
  async function putBack(){await T.idle(); await T.put(P.id,P.orig);
    await T.resync(); document.querySelector('[data-tab="none"]').click(); await T.idle();}
"""

DOWN_CHECKS: list[tuple] = [
 (
    '已投出下游:自動記成沒下文,他在卡上按「⏳ 等回音」,留下「他決定過」的記號',
    DOWN_JS + r"""
      await sentTab(); var c=T.card(P.id), st=(await T.state())[P.id]||{};
      if(st.oc!=='ghost')return '前置沒做成:卡不是沒下文('+st.oc+')';
      var b=c&&c.querySelector('[data-oc=""]'); if(!b)return '卡上沒有「⏳ 等回音」';
      b.click(); await T.idle(); st=(await T.state())[P.id]||{};
      var bad=[];
      if(st.oc)bad.push('按了等回音還是 '+st.oc);
      if(!st.ghost_no)bad.push('按了「⏳ 等回音」沒留下記號,下一輪會再被記成沒下文');
      document.querySelector('[data-tab="none"]').click();
      return bad.join('；');
    """,
    'down_auto_ghost'), (
    '已投出下游:…接著下一輪查應徵進度照樣查過、沒回音,也不會再把他的「等回音」改回沒下文',
    DOWN_JS + r"""
      await T.resync(); var st=(await T.state())[P.id]||{}, bad=[];
      if(P.ghosted.length||st.oc)bad.push('他按過「⏳ 等回音」,下一輪又被記成 '+(st.oc||'沒下文'));
      await putBack(); return bad.join('；');
    """,
    'down_next_round', {'with_previous': True}),
 (
    '已投出下游:「🔁 再投一次」把上一次的「不要記沒下文」記號一起收進歷史,新的一次照常會記沒下文',
    DOWN_JS + r"""
      await sentTab(); var c=T.card(P.id), b=c&&c.querySelector('[data-again]');
      if(!b){await putBack(); return '沒下文的卡上沒有「🔁 再投一次」';}
      b.click(); await T.idle(); var st=(await T.state())[P.id]||{}, bad=[], last=(st.tries||[]).slice(-1)[0]||{};
      if(st.ghost_no)bad.push('再投一次後還留著上一次的 ghost_no,這一次永遠不會自動記沒下文');
      if(!last.ghost_no)bad.push('上一次的 ghost_no 沒收進 tries');
      await putBack(); return bad.join('；');
    """,
    'down_ghost_he_undid_before'),
 (
    '已投出下游:沒下文被回音改成面試,按「不對,復原」回到原本的沒下文與日期,不留面試日期',
    DOWN_JS + r"""
      await sentTab(); var c=T.card(P.id), u=c&&c.querySelector('[data-ocundo]');
      if(!u){await putBack(); return '卡上沒有「不對,復原」';}
      u.click(); await T.idle(); var st=(await T.state())[P.id]||{}, bad=[];
      if(st.oc!=='ghost')bad.push('復原後不是沒下文:'+st.oc);
      if(JSON.stringify(st.oc_at||{})!==JSON.stringify({ghost:P.ghostAt}))
        bad.push('復原後日期不是原本的:'+JSON.stringify(st.oc_at)+'(原本 ghost '+P.ghostAt+')');
      await putBack(); return bad.join('；');
    """,
    'down_ghost_then_interview'),
 (
    '已投出下游:照應徵紀錄記的那一份履歷,卡上附引句;按「不對,復原」就拿掉,再按復原放回來',
    DOWN_JS + r"""
      await sentTab(); var bad=[], c=T.card(P.id), u=c&&c.querySelector('[data-swundo]');
      if(!u){await putBack(); return '卡上沒有「不對,復原」';}
      if(c.textContent.indexOf('應徵履歷:中文版(檢查用)')<0)bad.push('卡上沒有應徵紀錄的引句');
      var was=((await T.state())[P.id]||{}).sent_v;
      u.click(); await T.idle(); var st=(await T.state())[P.id]||{};
      if(st.sent_v||st.sent_att)bad.push('按了還留著寄出的那一份:'+st.sent_v);
      if(st.app!=='sent')bad.push('按了把已投出也改掉:'+st.app);
      if(T.card(P.id).querySelector('[data-swundo]'))bad.push('按了那一行還在');
      var ub=document.querySelector('#snack.on .snack-undo');
      if(!ub)bad.push('沒有復原'); else{ub.click(); await T.idle(); st=(await T.state())[P.id]||{};
        if(st.sent_v!==was)bad.push('復原後寄出的那一份沒回來:'+st.sent_v);}
      await putBack(); return bad.join('；');
    """,
    'down_sent_with'),
 (
    '已投出下游:查應徵進度那一列,沒跑成、部分完成、沒東西可查都講得出來,前兩種附「看紀錄」;跑完跳通知',
    r"""
      var of=window.fetch, fake=null, bad=[];
      window.fetch=function(u){var p=of.apply(this,arguments);
        if(fake&&String(u).indexOf('/api/rev')===0)return p.then(function(r){return r.json();}).then(function(v){
          v.replies=fake; return new Response(JSON.stringify(v),{status:200,headers:{'Content-Type':'application/json'}});});
        return p;};
      try{
        document.querySelector('[data-tab="sent"]').click(); await T.idle();
        var cases=[{phase:'incomplete',msg:'甲 1 個來源進不去',log:true},{phase:'failed',msg:'乙 agent 交件無法使用',log:true},
                   {phase:'nothing',msg:'丙 現在沒有在等回音的卡',log:false}];
        for(var i=0;i<cases.length;i++){var k=cases[i];
          fake={phase:k.phase,running:false,msg:k.msg,n:2,done:1,finished_at:Date.now()/1000};
          // 每次看都再叫它拿一次:剛好碰上 20 秒輪詢在路上時,那一次 sync 會被略過
          var ok=await T.until(function(){T.sync(); var b=document.getElementById('replybar'); return b&&b.textContent.indexOf(k.msg)>=0;},6000);
          if(!ok){bad.push(k.phase+' 那一列看不到「'+k.msg+'」'); continue;}
          if(k.log&&!document.querySelector('#replybar [data-showlog="replies"]'))bad.push(k.phase+' 那一列沒有「看紀錄」');}
        fake={phase:'run',running:true,n:2,done:0,t0:Date.now()/1000};
        await T.until(function(){T.sync(); return /查應徵進度中/.test((document.getElementById('replybar')||{}).textContent||'');},6000);
        fake={phase:'incomplete',running:false,msg:'丁 跑完了',n:2,done:1,finished_at:Date.now()/1000};
        if(!await T.until(function(){T.sync(); return /查應徵進度/.test(T.snack());},6000))bad.push('查應徵進度跑完沒有跳通知');
      }finally{window.fetch=of;}
      T.sync(); await T.idle(); document.querySelector('[data-tab="none"]').click();
      return bad.join('；');
    """),
 (
    '已投出下游:已結束的卡(沒錄取)不再掛「要你做」',
    DOWN_JS + r"""
      await sentTab(); var bad=[], c=T.card(P.id), todo=document.querySelector('#app .todo');
      if(!c)bad.push('找不到那張沒錄取的卡');
      if(todo&&todo.textContent.indexOf('完成線上測驗(檢查用)')>=0)bad.push('已投出頁最上面還列著沒錄取那張的待辦');
      if(c&&/要你做/.test(c.textContent))bad.push('沒錄取的卡上還寫「要你做」');
      await putBack(); return bad.join('；');
    """,
    'down_ended_with_todo'),
 (
    '已投出下游:已投出頁的公司選單沒有「這家全部移除」(單張已投出的卡本來就不給移除)',
    r"""
      document.querySelector('[data-tab="sent"]').click(); await T.idle();
      var n=document.querySelectorAll('#app [data-corm]').length;
      document.querySelector('[data-tab="none"]').click();
      return n?'已投出頁有 '+n+' 家的選單還能「這家全部移除」,按下去已投出的卡全被收走':'';
    """),
 (
    '已投出下游:自動記成沒下文那一行寫真的天數;查應徵進度的說明講的是你設定的來源',
    DOWN_JS + r"""
      await sentTab(); var bad=[], c=T.card(P.id), line=c&&c.querySelector('.rp-auto');
      if(!line)bad.push('卡上沒有自動改狀態那一行');
      else if(line.textContent.indexOf(P.by)<0)bad.push('那一行沒寫「'+P.by+'」:'+line.textContent.trim().slice(0,60));
      var rb=document.querySelector('#replybar [data-replyrun]'), t=rb?rb.getAttribute('title')||'':'';
      if(t.indexOf('你設定的')<0)bad.push('查應徵進度的說明沒講查的是你設定的來源:'+t.slice(0,40));
      await putBack(); return bad.join('；');
    """,
    'down_auto_ghost'),
 (
    '已投出下游:照回音自動改狀態那一行,回音沒有標題時寫摘要,不寫空的「照「」改成」',
    DOWN_JS + r"""
      await sentTab(); var bad=[], c=T.card(P.id), line=c&&c.querySelector('.rp-auto');
      if(!line)bad.push('卡上沒有自動改狀態那一行');
      else{if(/照「」/.test(line.textContent))bad.push('那一行寫成「照「」改成」');
        if(line.textContent.indexOf('Unfortunately')<0)bad.push('那一行沒講照哪一則回音:'+line.textContent.trim().slice(0,60));
        if(line.textContent.indexOf('agent 判斷')<0)bad.push('那一行沒標明信算哪一種是 agent 判斷');}
      await putBack(); return bad.join('；');
    """,
    'down_reject_without_subject'),
 (
    '已投出下游:同一封信也對到別張卡,不自動改結果,卡上寫「可能是這封」附原文;按「知道了」收掉、可以復原',
    DOWN_JS + r"""
      await sentTab(); var bad=[], c=T.card(P.id), st=(await T.state())[P.id]||{};
      if(st.oc)bad.push('分不出是哪一張還是自動改了結果:'+st.oc);
      var line=c&&c.querySelector('.rp-maybe');
      if(!line){await putBack(); return bad.concat(['卡上沒有「可能是這封」']).join('；');}
      if(!line.querySelector('a[href*="bcmaybe1"]'))bad.push('「可能是這封」沒附原文連結');
      if(line.textContent.indexOf(P.other)<0&&line.textContent.indexOf('other-card')<0)bad.push('沒講同一封也對到哪一張:'+line.textContent.trim().slice(0,80));
      if(!c.querySelector('[data-oc="rej"]'))bad.push('卡上沒有讓他自己按的結果鈕');
      var ok=line.querySelector('[data-rpmaybe]'); if(!ok)bad.push('沒有「知道了」');
      else{ok.click(); await T.idle(); c=T.card(P.id);
        if(c&&c.querySelector('.rp-maybe'))bad.push('按了知道了還在');
        var u=document.querySelector('#snack.on .snack-undo'); if(!u)bad.push('知道了沒有復原');
        else{u.click(); await T.idle(); c=T.card(P.id); if(!(c&&c.querySelector('.rp-maybe')))bad.push('復原後「可能是這封」沒回來');}}
      await putBack(); return bad.join('；');
    """,
    'down_maybe_letter'),
 (
    '已投出下游:「← 退回可以投了」連回音、查過日期、證據說明、沒下文記號一起收;復原全部放回',
    DOWN_JS + r"""
      await sentTab(); var bad=[], c=T.card(P.id), b=c&&c.querySelector('[data-back="ship"]');
      if(!b){await putBack(); return '還在等回音的卡上沒有「← 退回可以投了」';}
      b.click(); await T.idle(); var st=(await T.state())[P.id]||{};
      ['replies','ev','ghost_no'].forEach(function(k){if(k in st)bad.push('退回後還留著 '+k);});
      var u=document.querySelector('#snack .snack-undo'); if(!u)bad.push('沒有復原');
      else{u.click(); await T.idle(); st=(await T.state())[P.id]||{};
        ['replies','ev','ghost_no','sent_at'].forEach(function(k){if(!(k in st))bad.push('復原後 '+k+' 沒放回來');});}
      await putBack(); return bad.join('；');
    """,
    'down_waiting_with_replies'),
]
CHECKS=CHECKS+DOWN_CHECKS


def place_case(board):
    """流程四階各一張、公司都在封鎖名單上(名單直接寫進去:看板按封鎖會先把流程裡的退出來,寫法不同的那一條就退不到),
    再一張已移除。原本的封鎖名單回傳給檢查自己還原。"""
    import card
    jobs = {j['id']: j for j in bd.load(board)['data']['jobs']}
    before = {}

    def block(fb, ids):
        before['b'] = fb.get('__block__')
        fb['__block__'] = list(fb.get('__block__') or []) + [card.company(jobs[i]) for i in ids[:4]]
    r = _seed(board, [{'app': 'prep'}, {'app': 'ready'}, {'app': 'ship'}, {'app': 'sent', 'sent_at': '2026-01-01'},
                      {'rm': '2026-01-01'}], block)
    return dict(r, block0=before['b'])


PRE['place_case'] = place_case
CHECKS.append((
    '每個分頁都畫得出東西、不丟例外;籤上的數字 = 那一頁實際畫出來的張數(公司被封鎖、停在流程裡的卡也一樣;已投出的照列)',
    r"""
      await T.resync(); var bad=[], errs=[]; window.onerror=function(m){errs.push(String(m));};
      for(const t of [...document.querySelectorAll('#tabs [data-tab]')].map(function(x){return x.getAttribute('data-tab');})){
        document.querySelector('#tabs [data-tab="'+t+'"]').click(); await T.idle();
        if(!document.getElementById('app').textContent.trim())bad.push(t+' 空白');
        if(t==='cfg')continue;
        var clr=document.querySelector('#app [data-clearall]'); if(clr){clr.click(); await T.idle();}
        [...document.querySelectorAll('#app .cohead')].forEach(function(h){if(!h.parentNode.open)h.click();}); await T.idle();
        var drawn=document.querySelectorAll(t==='iv'?'#app .iv-job':'#app article[data-fid]').length,
            n=+document.querySelector('#tabs [data-tab="'+t+'"] .n').textContent;
        if(n!==drawn)bad.push(t+':籤上 '+n+' 張,頁面畫 '+drawn+' 張');
        if(t==='sent'&&!T.card(P.ids[3]))bad.push('封鎖一家已經投過的公司,它已投出的卡從已投出頁消失了');}
      await T.put('__block__',P.block0||[]);     // 頁面自己的封鎖名單至少是 [];送 null 刪掉的話頁面會留著舊的
      await T.resync(); document.querySelector('[data-tab="none"]').click();
      return bad.concat(errs.length?['例外:'+errs.join('|')]:[]).join('；');
    """,
    'place_case',
))
# ── 上游(找缺 → 表態 → 準備履歷 → 待你決定 → 可以投了)的規矩 ──
def orphan_custom_case(board):
    """待你決定兩張卡都用副本那份履歷:一張留著換履歷之前那份的客製紀錄(等你看),一張是現在這份在等你看。"""
    import board_doc as bd
    parsed = bd.load(board)
    fb = json.loads(parsed['fb'])
    ready = [j['id'] for j in parsed['data']['jobs']
             if (fb.get(j['id']) or {}).get('app') == 'ready' and not (fb.get(j['id']) or {}).get('rm')][:2]
    if len(ready) < 2:
        raise ValueError('示範看板待你決定少於兩張')

    def mut(f):
        for u in ready:
            f[u].update(resume_id=CHECK_RESUME, lang='zh')
        f[ready[0]]['custom_docs'] = {'resume:old-gone': {'status': 'review', 'name': '換掉的那份'}}
        f[ready[1]]['custom_docs'] = {'resume:' + CHECK_RESUME + ':zh': {'status': 'review', 'name': '看板檢查履歷'}}
    bd.set_fb(mut, live=board, by='board_check')
    return {'orphan': ready[0], 'pending': ready[1]}


PRE['orphan_custom_case'] = orphan_custom_case
CHECKS.append((
    '上游:換了履歷留下的舊客製紀錄不擋這張、不給收下,卡上給一顆清掉;現在這份在等你看照樣擋',
    r"""
      var bad=[];
      document.querySelector('[data-tab="ready"]').click(); await T.resync();
      document.querySelectorAll('#app .cohead').forEach(function(h){if(!h.parentNode.open)h.click();}); await T.idle();
      var a=T.card(P.orphan), b=T.card(P.pending);
      if(!a||!b)return '待你決定找不到案例卡';
      var gate=(a.querySelector('.stage-blocked')||{}).textContent||'';
      if(/客製/.test(gate))bad.push('換掉的那份客製紀錄還擋著這張('+gate+')');
      if(a.querySelector('[data-cust-action="accept"][data-cust-item="resume:old-gone"]'))bad.push('不會寄的那份還給「收下」');
      var clr=a.querySelector('[data-cust-action="clear"][data-cust-item="resume:old-gone"]');
      if(!clr)bad.push('不會寄的那份沒有清掉的按鈕');
      if(!/等你看/.test((b.querySelector('.stage-blocked')||{}).textContent||''))bad.push('現在這份在等你看,卻沒擋');
      if(clr){clr.click();
        var gone=await T.until(async function(){return !(((await T.state())[P.orphan]||{}).custom_docs);});
        if(!gone)bad.push('按了清掉,紀錄還在('+T.snack()+')');}
      return bad.join('；');
    """,
    'orphan_custom_case', {'fresh_page': True},
))


def _ship_settings(resumes=(), attachments=(), files=()):
    """透過副本的設定 API 加幾份假的履歷/附件(檔案先傳上去);回原本的設定,檢查最後自己還原。
    另外確保語言清單有中文、英文兩個。"""
    settings = sandbox('/api/settings', timeout=60)['settings']
    original = copy.deepcopy(settings)
    for rel, text in files:
        sandbox('/api/file?path=' + rel, text.encode('utf-8'), method='PUT', headers={'User-Agent': 'board-check'},
                timeout=60)
    resume = settings.setdefault('resume', {})
    resume['langs'] = list(dict.fromkeys(list(resume.get('langs') or []) + ['zh', 'en']))
    resume['resumes'] = list(resume.get('resumes') or []) + list(resumes)
    resume['attachments'] = list(resume.get('attachments') or []) + list(attachments)
    sandbox('/api/settings', {'settings': settings}, timeout=60)
    return original


def _ready_cards(board, n):
    import board_doc as bd
    parsed = bd.load(board)
    fb = json.loads(parsed['fb'])
    live = [j['id'] for j in parsed['data']['jobs'] if not (fb.get(j['id']) or {}).get('rm')]
    # 示範看板的待你決定不夠:不夠的從還沒進流程的卡搬進來
    picked = ([u for u in live if (fb.get(u) or {}).get('app') == 'ready'] +
              [u for u in live if not (fb.get(u) or {}).get('app')])[:n]
    if len(picked) < n:
        raise ValueError(f'示範看板湊不到 {n} 張卡')

    def mut(f):
        for u in picked:
            m = f.setdefault(u, {})
            m.update(app='ready', resume_id=CHECK_RESUME, lang='zh')
            for k in ('custom_docs', 'custom_file', 'variant'):
                m.pop(k, None)
    bd.set_fb(mut, live=board, by='board_check')
    return picked


def _upload_custom(url, item):
    """用看板「上傳自己的客製版」那條路收下一份(伺服器記它是從現在哪一份原始檔做的)。"""
    q = urllib.parse.urlencode({'u': url, 'item': item, 'name': 'board-check-custom.pdf'})
    sandbox('/api/card-file?' + q, b'%PDF-1.4 board-check custom', method='PUT', headers={'User-Agent': 'board-check'},
            timeout=60)


def stale_custom_case(board):
    """待你決定三張卡都用副本那份履歷(中文)、都收下了自己上傳的客製版:一張原始檔沒換,
    一張收下之後原始檔換過(簽章對不上),一張收下的是中文、現在換成英文(那份履歷英文有自己的原始檔)。"""
    import board_doc as bd
    original = _ship_settings(files=[('resume/board-check-en.txt', 'English resume for board check.')])
    settings = sandbox('/api/settings', timeout=60)['settings']
    for r in settings['resume']['resumes']:
        if r.get('id') == CHECK_RESUME:
            r.setdefault('files', {})['en'] = 'resume/board-check-en.txt'
    sandbox('/api/settings', {'settings': settings}, timeout=60)
    cards = _ready_cards(board, 3)
    key = 'resume:' + CHECK_RESUME + ':zh'
    for u in cards:
        _upload_custom(u, key)

    def mut(f):
        f[cards[1]]['custom_docs'][key]['source_sig'] = '0' * 64
        f[cards[2]]['lang'] = 'en'
    bd.set_fb(mut, live=board, by='board_check')
    return {'fresh': cards[0], 'stale': cards[1], 'other_lang': cards[2], 'original': original}


PRE['stale_custom_case'] = stale_custom_case
CHECKS.append((
    '上游:已收下的客製版在原始檔換過、或換了語言之後,卡上照實講不寄它,預覽也換回原始檔',
    r"""
      var bad=[];
      try{
      document.querySelector('[data-tab="ready"]').click(); await T.resync();
      document.querySelectorAll('#app .cohead').forEach(function(h){if(!h.parentNode.open)h.click();}); await T.idle();
      function row(id){var c=T.card(id); return c?[...c.querySelectorAll('.cust-doc')].map(function(x){return x.textContent;}).join(' | '):null;}
      // 卡上「📄」那顆預覽的是客製版還是原始檔
      function preview(id){var b=T.card(id)&&T.card(id).querySelector('.ship-rz'); return b?b.getAttribute('data-rzkind'):'';}
      var fresh=row(P.fresh), stale=row(P.stale), other=row(P.other_lang);
      if(fresh===null||stale===null||other===null)return '待你決定找不到案例卡';
      if(!/已收下/.test(fresh))bad.push('原始檔沒換的那張沒寫已收下('+fresh+')');
      if(/已收下/.test(stale)||!/原始檔換過/.test(stale))bad.push('原始檔換過的那張還寫已收下,或沒講原始檔換過('+stale+')');
      if(/已收下/.test(other)||!/中文/.test(other))bad.push('換成英文的那張還寫中文那份已收下,或沒講那是中文的('+other+')');
      if(preview(P.fresh)!=='custom')bad.push('原始檔沒換的那張預覽不是客製版');
      if(preview(P.stale)==='custom')bad.push('原始檔換過的那張預覽還是客製版');
      if(preview(P.other_lang)==='custom')bad.push('換成英文的那張預覽還是中文的客製版');
      } finally {
        await fetch('/api/settings',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({settings:P.original})});
      }
      return bad.join('；');
    """,
    'stale_custom_case', {'fresh_page': True},
))


def crowd_case(board):
    """應徵人數的四種存法各一張:沒有上限、30 人(以前是 0 人)、0 人、舊卡的頁面原文;其他卡沒有這份資料。"""
    import board_doc as bd
    from collections import OrderedDict
    ids = []

    def mut(data, _fb):
        by_company = OrderedDict()
        for job in data['jobs']:
            for key in ('applicants', 'applicants_at', 'applicants_log', 'applicants_upper'):
                job.pop(key, None)
            by_company.setdefault(job.get('company') or job['target'], job)
        cases = ({'applicants': '沒有上限'}, {'applicants': 30, 'applicants_log': [['2026-01-01', 0], ['2026-01-02', 30]]},
                 {'applicants': 0}, {'applicants': '兩週內 6~10 人'})
        for job, case in zip(by_company.values(), cases):
            job.update(case)
            ids.append(job['id'])
    bd.set_data(mut, live=board)
    return {'ids': ids}


PRE['crowd_case'] = crowd_case
CHECKS.append((
    '應徵人數:沒有上限、人數變多、0 人、舊卡的原文各照存的意思寫;排「應徵少」時人少的在前,看不出人數的在後',
    r"""
      var bad=[], q=function(x){return document.querySelector(x);};
      q('[data-tab="all"]').click(); await T.idle();
      q('[data-ctl="sort"]').click(); await T.idle(); q('#ctlmenu .ctlopt[data-val="few"]').click(); await T.idle();
      document.querySelectorAll('#app .cogrp').forEach(function(d){if(!d.open)d.querySelector('summary').click();}); await T.idle();
      var want=['應徵人數沒有上限','最多 30 人應徵(原 0 人)','最多 0 人應徵','兩週內 6~10 人應徵'];
      P.ids.forEach(function(id,i){var c=T.card(id);
        if(!c||c.textContent.indexOf(want[i])<0)bad.push('該寫「'+want[i]+'」的那張沒這樣寫');});
      var order=[...document.querySelectorAll('#app article[data-fid]')].map(function(a){return P.ids.indexOf(a.getAttribute('data-fid'));});
      if(order.slice(0,3).join()!=='2,1,0')bad.push('應徵少的排法前三張該是 0 人、30 人、沒有上限,是 '+order.slice(0,3).join());
      if(order.indexOf(3)<3)bad.push('舊卡的原文看不出人數,該排在後面');
      return bad.join('；');
    """,
    'crowd_case', {'fresh_page': True},
))


def eligible_case(board):
    """一份附件只搭第一份履歷,另外還有第二份履歷。"""
    original = _ship_settings(
        resumes=[{'id': 'bc-second', 'name': '第二份履歷', 'enabled': True, 'files': {'zh': 'resume/bc-second-zh.md'}}],
        attachments=[{'id': 'bc-att', 'name': '只搭一份的附件', 'enabled': True, 'resume_ids': [CHECK_RESUME],
                      'files': {'zh': 'resume/bc-att-zh.md'}}],
        files=[('resume/bc-second-zh.md', '# 第二份履歷'), ('resume/bc-att-zh.md', '# 附件')])
    return {'first': CHECK_RESUME, 'original': original}


PRE['eligible_case'] = eligible_case
CHECKS.append((
    '設定頁:附件只搭一份履歷時,取消那一份會留著勾、說怎麼不附;其他勾選照改,改完畫面跟著變',
    r"""
      var bad=[];
      try{
        document.querySelector('[data-tab="cfg"]').click(); await T.idle();
        function box(rid){return document.querySelector('#app input[data-cfeligible="bc-att|'+rid+'"]');}
        function on(){return [box(P.first),box('bc-second')].map(function(b){return b&&b.checked?1:0;}).join('');}
        if(!box(P.first)||on()!=='10')return '一開始該只勾第一份履歷,是 '+on();
        box(P.first).click(); await T.idle();
        if(on()!=='10')bad.push('取消最後一份之後變成 '+on()+'(空的存下來就是每一份都附)');
        if(!/至少選一份履歷/.test(T.snack())||!/附上這份附件/.test(T.snack()))bad.push('沒說怎麼不附這份附件:'+T.snack());
        box('bc-second').click(); await T.idle(); if(on()!=='11')bad.push('多勾第二份之後是 '+on());
        box(P.first).click(); await T.idle(); if(on()!=='01')bad.push('換成只搭第二份之後是 '+on());
      } finally {
        await fetch('/api/settings',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({settings:P.original})});
      }
      return bad.join('；');
    """,
    'eligible_case', {'fresh_page': True},
))


def ship_pick_case(board):
    """待你決定一張卡用副本那份履歷(中文);設定多一份「第二份履歷」(中英文都有)和一份只搭它、只有中文的附件。"""
    original = _ship_settings(
        resumes=[{'id': 'bc-second', 'name': '第二份履歷', 'enabled': True,
                  'files': {'zh': 'resume/bc-second-zh.md', 'en': 'resume/bc-second-en.md'}}],
        attachments=[{'id': 'bc-att', 'name': '只搭第二份的附件', 'enabled': True, 'resume_ids': ['bc-second'],
                      'files': {'zh': 'resume/bc-att-zh.md'}}],
        files=[('resume/bc-second-zh.md', '# 第二份履歷'), ('resume/bc-second-en.md', '# Second resume'),
               ('resume/bc-att-zh.md', '# 附件')])
    return {'id': _ready_cards(board, 1)[0], 'second': 'bc-second', 'att': '只搭第二份的附件', 'original': original}


PRE['ship_pick_case'] = ship_pick_case
CHECKS.append((
    '上游:按了版本或語言,一秒內卡上的要寄的檔案(履歷、語言、附件)就等於後台算的,不等存檔、不等重建',
    r"""
      var bad=[];
      try{
      document.querySelector('[data-tab="ready"]').click(); await T.resync();
      document.querySelectorAll('#app .cohead').forEach(function(h){if(!h.parentNode.open)h.click();}); await T.idle();
      function shown(){var c=T.card(P.id); if(!c)return null;
        var on=c.querySelector('.vd-b[data-vd].on'), lg=c.querySelector('.vd-b.lg.on'), rz=c.querySelector('.ship-rz,.ship-rz-missing');
        return {resume:on?on.getAttribute('data-vv'):'', lang:lg?lg.getAttribute('data-lv'):'', rz:rz?rz.textContent:'',
          atts:[...c.querySelectorAll('.ship-att .att-pill')].map(function(x){return x.getAttribute('title').replace(/^預覽 /,'');}).join('|')};}
      async function backend(){return (await fetch('/api/ship-files?u='+encodeURIComponent(P.id))).json();}
      function differ(s,r){
        var atts=(r.files||[]).filter(function(f){return f.kind==='attachment';}).map(function(f){return f.name;}).join('|');
        return (!s||s.resume!==r.resume_id||s.lang!==r.lang||s.rz.indexOf(r.resume_name)<0||s.atts!==atts)?
          '畫面 '+JSON.stringify(s)+',後台算的是 '+JSON.stringify({resume:r.resume_id,lang:r.lang,name:r.resume_name,atts:atts}):'';}
      var c=T.card(P.id); if(!c)return '待你決定找不到案例卡';
      var b=c.querySelector('.vd-b[data-vv="'+P.second+'"]'); if(!b)return '卡上沒有「第二份履歷」那顆(設定新加的履歷沒出現)';
      var t0=Date.now(); b.click();
      var s=await T.until(function(){var x=shown(); return x&&x.resume===P.second&&x.atts.indexOf(P.att)>=0&&x;},1000);
      if(!s)bad.push('按了第二份履歷,1 秒內卡上的附件沒換('+JSON.stringify(shown())+')');
      // 按下去就送後台、等它回話(#343):存好的就是按的那一份
      await T.idle(); if(((((await T.state())[P.id])||{}).resume_id)!==P.second)bad.push('按了第二份履歷,後台沒存成那一份');
      await T.idle();
      var d=differ(shown(),await backend()); if(d)bad.push('按了履歷之後:'+d);
      var en=T.card(P.id).querySelector('.vd-b.lg[data-lv="en"]');
      if(!en)bad.push('卡上沒有英文那顆');
      else{en.click();
        if(!await T.until(function(){var x=shown(); return x&&x.lang==='en'&&x.atts.indexOf(P.att)<0;},1000))
          bad.push('按了英文,1 秒內只有中文的附件還列著('+JSON.stringify(shown())+')');
        await T.idle();
        d=differ(shown(),await backend()); if(d)bad.push('按了語言之後:'+d);}
      } finally {
        await fetch('/api/settings',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({settings:P.original})});
      }
      return bad.join('；');
    """,
    'ship_pick_case', {'fresh_page': True},
))


def source_replaced_case(board):
    """待你決定一張卡用副本那份履歷(中文),收下了自己上傳的客製版(從現在這份原始檔做的)。"""
    original = sandbox('/api/settings', timeout=60)['settings']
    url = _ready_cards(board, 1)[0]
    _upload_custom(url, 'resume:' + CHECK_RESUME + ':zh')
    return {'id': url, 'original': original, 'which': 'resume|' + CHECK_RESUME + '|zh'}


PRE['source_replaced_case'] = source_replaced_case
CHECKS.append((
    '上游:設定頁上傳新的原始履歷之後,不用重新整理,卡上就改成寄原始檔、講客製版不寄了',
    r"""
      var bad=[];
      try{
      function open(){document.querySelector('[data-tab="ready"]').click();
        document.querySelectorAll('#app .cohead').forEach(function(h){if(!h.parentNode.open)h.click();});}
      function row(){var c=T.card(P.id); return c?[...c.querySelectorAll('.cust-doc')].map(function(x){return x.textContent;}).join(' | '):'';}
      function preview(){var b=T.card(P.id)&&T.card(P.id).querySelector('.ship-rz'); return b?b.getAttribute('data-rzkind'):'';}
      open(); await T.idle();
      if(!/已收下/.test(row())||preview()!=='custom')return '案例卡一開始就不是「已收下、預覽客製版」('+row()+')';
      document.querySelector('[data-tab="cfg"]').click(); await T.idle();
      var inp=await T.until(function(){document.querySelectorAll('#app details.fold').forEach(function(x){x.open=true;});
        return document.querySelector('#app input[data-cfup="'+P.which+'"]');},5000);
      if(!inp)return '設定頁找不到那份履歷中文版的上傳';
      var dt=new DataTransfer(); dt.items.add(new File(['換過的原始履歷 '+Date.now()],'board-check-new.txt',{type:'text/plain'}));
      inp.files=dt.files; inp.dispatchEvent(new Event('change',{bubbles:true}));
      if(!await T.until(function(){return /傳好了/.test(T.snack());},8000))bad.push('上傳新的原始檔沒成('+T.snack()+')');
      await T.idle(); open();
      if(!await T.until(function(){return /原始檔換過/.test(row());},3000))bad.push('換了原始檔、沒重新整理,卡上還寫「'+row()+'」');
      if(preview()==='custom')bad.push('換了原始檔、沒重新整理,預覽還是客製版');
      } finally {
        await fetch('/api/settings',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({settings:P.original})});
      }
      return bad.join('；');
    """,
    'source_replaced_case', {'fresh_page': True},
))

def auto_prep_tried_case(board):
    """準備區一張卡:自動準備替它跑過一次(tried 有 prep:<id>)、沒產出也沒寫原因。只開自動準備。
    __auto__ 先寫好同一組開關:伺服器不會當成「剛打開」把整區記成不碰的 backlog(那樣卡上本來就不會寫會自動準備)。
    其他在流程裡的卡全記成不碰,副本不會真的跑準備區。"""
    import board_doc as bd
    parsed = bd.load(board)
    fb = json.loads(parsed['fb'])
    jobs = parsed['data']['jobs']
    # 要的是「沒產出」的準備卡:別條檢查(例如履歷預覽)可能已經在某張準備卡放了履歷,挑那張就會顯示已產出
    prep = [j['id'] for j in jobs if (fb.get(j['id']) or {}).get('app') == 'prep'
            and not (fb.get(j['id']) or {}).get('rm') and not j.get('prep_note')
            and not (j.get('resume') or {}).get('variants')]
    if not prep:
        # 前面「跑準備區」那條會把整區推去待你決定:自己放一張還沒進流程的卡進來
        spare = next((j['id'] for j in jobs if not (fb.get(j['id']) or {}).get('app')
                      and not (fb.get(j['id']) or {}).get('rm') and not j.get('prep_note')
                      and not (j.get('resume') or {}).get('variants')), None)
        if not spare:
            raise ValueError('示範看板沒有可以放進準備區的卡')
        bd.set_fb(lambda f: f.setdefault(spare, {}).__setitem__('app', 'prep'), live=board, by='board_check')
        fb = json.loads(bd.load(board)['fb'])
        prep = [spare]
    target = prep[0]
    others = sorted(j['id'] for j in jobs if (fb.get(j['id']) or {}).get('app') in ('prep', 'ready', 'ship')
                    and j['id'] != target)

    def mut(f):
        f['__auto__'] = {'since': '2026-01-01T00:00:00', 'skip': others, 'tried': ['prep:' + target], 'seen': {},
                         'flow': {'auto_prep': True, 'auto_advance': False, 'auto_fill': False}}
    bd.set_fb(mut, live=board, by='board_check')
    shot.flow(auto_prep=True)
    return {'id': target}


PRE['auto_prep_tried_case'] = auto_prep_tried_case
CHECKS.append((
    '上游:自動準備替這張跑過一次沒成功,卡上不再寫「會自動準備」,改叫他自己按',
    r"""
      var bad=[];
      try{
      document.querySelector('[data-tab="prep"]').click(); await T.idle();
      document.querySelectorAll('#app .cohead').forEach(function(h){if(!h.parentNode.open)h.click();}); await T.idle();
      var card=T.card(P.id); if(!card)return '準備區找不到那張卡';
      var t=card.textContent;
      if(/會自動準備/.test(t))bad.push('自動準備已經試過一次沒成功,卡上還寫「會自動準備」(自動流程不會再替它跑)');
      if(!/等產履歷/.test(t))bad.push('沒告訴他要自己按「準備履歷」');
      } finally {
""" + FLOW_OFF_JS + r"""
      }
      return bad.join('；');
    """,
    'auto_prep_tried_case', {'fresh_page': True},
))


def prep_why_case(board):
    """準備區好幾種原因的卡:自動準備開著,但每張都不是「自動會接」。打開自動準備之前就在的(skip)、其中一張試過一次、
    只試過一次的、上一輪沒產出的。其餘在流程裡的卡全記成不碰,副本不會真的跑準備區。
    回頁頂該寫的張數:wait 還沒準備的、old 交給自動會接的、tried、note。"""
    import board_doc as bd
    parsed = bd.load(board)
    fb = json.loads(parsed['fb'])
    jobs = parsed['data']['jobs']

    def built(j):
        return any(isinstance(x, dict) and (x.get('html') or x.get('html_lazy') or x.get('pages') or x.get('pages_n'))
                   for x in ((j.get('resume') or {}).get('variants') or {}).values())

    def unbuilt(j):
        return not (fb.get(j['id']) or {}).get('rm') and not built(j)

    def alive(j):
        return unbuilt(j) and not j.get('prep_note')
    noted = sum(1 for j in jobs if (fb.get(j['id']) or {}).get('app') == 'prep' and unbuilt(j) and j.get('prep_note'))
    prep = [j['id'] for j in jobs if (fb.get(j['id']) or {}).get('app') == 'prep' and alive(j)]
    spare = [j['id'] for j in jobs if not (fb.get(j['id']) or {}).get('app') and alive(j)]
    if len(prep) + len(spare) < 5:
        raise ValueError('示範看板湊不出 5 張可以放進準備區的卡')
    promote = spare[:max(0, 5 - len(prep))]
    prep += promote
    oldtried, tried, note = prep[2], prep[3], prep[4]
    old = [i for i in prep if i not in (oldtried, tried, note)]
    skip = sorted(j['id'] for j in jobs if j['id'] not in (tried, note))

    def mut(f):
        for i in promote:
            f.setdefault(i, {})['app'] = 'prep'
        f['__auto__'] = {'since': '2026-01-01T00:00:00', 'skip': skip, 'tried': ['prep:' + oldtried, 'prep:' + tried],
                         'seen': {}, 'flow': {'auto_prep': True, 'auto_advance': False, 'auto_fill': False}}
    bd.set_fb(mut, live=board, by='board_check')
    bd.set_data(lambda d, _fb: [j.__setitem__('prep_note', '抓不到 JD') for j in d['jobs'] if j['id'] == note], live=board)
    shot.flow(auto_prep=True)
    return {'wait': len(prep) + noted, 'old': len(old), 'tried': 2, 'note': 1 + noted}   # 原本就有「上一輪沒產出」的也是一種


PRE['prep_why_case'] = prep_why_case
CHECKS.append((
    '上游:準備履歷頁頂照原因分開寫各幾張、加起來等於還沒準備的張數;「開自動前就在的 N 張也交給自動」不算自動試過的;試過一次、沒產出的不叫人按「準備」',
    r"""
      var bad=[];
      try{
      document.querySelector('[data-tab="prep"]').click(); await T.idle();
      var bar=await T.until(function(){return document.querySelector('#app .stbar.wait');},5000);
      if(!bar)return '準備履歷頁頂沒有「還沒準備履歷」那一行';
      var t=bar.textContent, h=/(\d+) 張還沒準備履歷/.exec(t);
      if(!h||+h[1]!==P.wait)bad.push('頁頂寫「'+(h?h[1]:'?')+' 張還沒準備履歷」,實際是 '+P.wait+' 張');
      var parts=t.split(' · ').slice(1), sum=0, got={};
      parts.forEach(function(x){var m=/^(\d+) 張/.exec(x); var n=m?+m[1]:(/^都/.test(x)?P.wait:0); sum+=n;
        if(/打開自動準備之前/.test(x))got.old=n; else if(/自動試過/.test(x))got.tried=n; else if(/沒產出/.test(x))got.note=n;
        // 只有「打開之前就在這裡」的叫人按「準備」;試過一次、沒產出的指到各張卡上的原因
        var go=/按上面的「準備」/.test(x);
        if(/打開自動準備之前/.test(x)&&!go)bad.push('「打開之前就在這裡」那一列沒叫人按「準備」:'+x);
        if(/自動試過|沒產出/.test(x)&&go)bad.push('這一列不該叫人按「準備」,要指到卡上的原因:'+x);
        if(/自動試過|沒產出/.test(x)&&!/卡上/.test(x))bad.push('這一列沒指到各張卡上的原因:'+x);});
      if(sum!==P.wait)bad.push('各原因的張數加起來是 '+sum+',不等於還沒準備的 '+P.wait+' 張:'+t);
      ['old','tried','note'].forEach(function(k){if(got[k]!==P[k])bad.push('「'+k+'」那一種頁頂寫 '+got[k]+' 張,實際是 '+P[k]+' 張:'+t);});
      var b=document.querySelector('#app [data-autotake="prep"]'), n=b&&/(\d+) 張也交給自動/.exec(b.textContent);
      if(!n)bad.push('沒有「開自動前就在的 N 張也交給自動」');
      else if(+n[1]!==P.old)bad.push('按鈕寫 '+n[1]+' 張,交出去自動會接的只有 '+P.old+' 張(自動試過的不算)');
      } finally {
""" + FLOW_OFF_JS + r"""
      }
      return bad.join('；');
    """,
    'prep_why_case', {'fresh_page': True},
))


def auto_prep_sync_case(board):
    """自動準備關著時先有準備卡,再打開;用來重現開關儲存時已有同步進行。"""
    import board_doc as bd
    parsed = bd.load(board)
    fb, jobs = json.loads(parsed['fb']), parsed['data']['jobs']

    def built(j):
        variants = ((j.get('resume') or {}).get('variants') or {})
        return any(isinstance(v, dict) and (v.get('html') or v.get('html_lazy') or v.get('pages') or v.get('pages_n'))
                   for v in variants.values())

    ids = [j['id'] for j in jobs if not (fb.get(j['id']) or {}).get('rm')
           and not (fb.get(j['id']) or {}).get('app') and not j.get('bk') and not built(j)
           and not j.get('prep_note')][:3]     # prep_note 在職缺資料上:有它的卡後台不排進自動準備,會讓「交接」兩項假紅
    if len(ids) < 2:
        raise ValueError('示範看板沒有兩張可用來驗同步中的準備卡')

    def mut(f):
        for i in ids:
            f.setdefault(i, {})['app'] = 'prep'
        f['__auto__'] = {'since': '2026-01-01T00:00:00', 'skip': [], 'tried': [], 'seen': {},
                         'flow': {'auto_prep': False, 'auto_advance': False, 'auto_fill': False}}

    bd.set_fb(mut, live=board, by='board_check')
    shot.flow(auto_prep=False)
    return {'ids': ids}


PRE['auto_prep_sync_case'] = auto_prep_sync_case
CHECKS.append((
    '準備履歷:存好自動準備後重讀失敗,照實告訴他現有卡還沒交接',
    r"""
      var bad=[], of=window.fetch, readFailed=false;
      try{
        document.querySelector('[data-tab="prep"]').click(); await T.resync();
        window.fetch=function(input){
          var url=typeof input==='string'?input:input.url;
          if(url==='/api/rev'&&!readFailed){
            var args=arguments;
            return of.call(window,'/api/settings').then(function(r){return r.json();}).then(function(c){
              if(((c.settings||{}).flow||{}).auto_prep===true){
                readFailed=true; return Promise.reject(new Error('board_check:模擬重讀狀態失敗'));
              }
              return of.apply(window,args);
            });
          }
          return of.apply(this,arguments);
        };
        T.press('#app [data-autoprep]');
        var on=await T.until(async function(){var c=await fetch('/api/settings').then(function(r){return r.json();});
          return ((c.settings||{}).flow||{}).auto_prep===true;},10000);
        if(!on)bad.push('按了「打開自動準備」,設定沒有存成開啟');
        await T.idle();
        var msg=(document.querySelector('#snack.on')||{}).textContent||'';
        if(!readFailed)bad.push('沒有攔到存好設定後的狀態重讀');
        if(!/自動準備已打開/.test(msg)||!/現有的卡還沒交給它/.test(msg))
          bad.push('重讀失敗後沒有照實說設定已開、這頁現有的卡還沒交接:「'+msg+'」');
        if(!/稍後/.test(msg)||!/開自動前就在的/.test(msg))
          bad.push('沒有告訴他稍後按「開自動前就在的 N 張也交給自動」補交:「'+msg+'」');
      }finally{
        window.fetch=of; await T.idle();
""" + FLOW_OFF_JS + PREP_STOP_JS + r"""
      }
      return bad.join('；');
    """,
    'auto_prep_sync_case', {'fresh_page': True},
))
CHECKS.append((
    '準備履歷:同步正在跑時按「打開自動準備」,交接用存好設定後的新狀態',
    r"""
      var bad=[], of=window.fetch, releaseSync;
      try{
        document.querySelector('[data-tab="prep"]').click(); await T.resync();
        window.fetch=function(input){
          var url=typeof input==='string'?input:input.url, args=arguments;
          if(url==='/api/source-sync'&&!releaseSync)return new Promise(function(resolve,reject){
            releaseSync=function(){of.apply(window,args).then(resolve,reject);};});
          return of.apply(this,arguments);
        };
        T.sync();
        if(!await T.until(function(){return !!releaseSync;},5000))return '沒有攔到背景同步的 /api/source-sync';
        T.press('#app [data-autoprep]');
        var on=await T.until(async function(){var c=await fetch('/api/settings').then(function(r){return r.json();});
          return ((c.settings||{}).flow||{}).auto_prep===true;},10000);
        if(!on)bad.push('按了「打開自動準備」,設定沒有存成開啟');
        releaseSync(); releaseSync=null; window.fetch=of;
        await T.idle();
        // 打開自動準備後 1.5 秒自動流程就會把這幾張派出去(機器忙時可能在下面讀之前):排進自動準備,或已經派出去(記成試過),
        // 兩種都算交接了;先讀下一步再讀標記,派出去發生在兩次讀取之間也看得到 tried
        var nx=await fetch('/api/next').then(function(r){return r.json();});
        var saved=await T.state(), skipped=(saved.__auto__||{}).skip||[], tried=(saved.__auto__||{}).tried||[];
        (P.ids||[]).forEach(function(id){if(skipped.indexOf(id)>=0)bad.push('同步中的舊狀態讓卡沒有交接: '+id);});
        (P.ids||[]).forEach(function(id){var auto=nx[id]&&nx[id].auto&&nx[id].auto.do==='prep';
          if(!auto&&tried.indexOf('prep:'+id)<0)bad.push('存好設定後仍未排進自動準備: '+id);});
      }finally{
        if(releaseSync){releaseSync(); releaseSync=null;}
        window.fetch=of; await T.idle();
""" + FLOW_OFF_JS + PREP_STOP_JS + r"""
      }
      return bad.join('；');
    """,
    'auto_prep_sync_case', {'fresh_page': True},
))


def approved_lang_case(board):
    """一張可以投了的卡:agent 填好、他確認送出了;語言沒自己選過(卡上亮的是 agent 判的那個)。"""
    import board_doc as bd
    parsed = bd.load(board)
    fb = json.loads(parsed['fb'])
    job = next(j for j in parsed['data']['jobs'] if (fb.get(j['id']) or {}).get('app') == 'ship'
               and not (fb.get(j['id']) or {}).get('rm') and not ((fb.get(j['id']) or {}).get('form') or {}).get('lock'))

    def mut(f):
        m = f[job['id']]
        m['resume_id'] = CHECK_RESUME   # 沒挑履歷的卡兩排按鈕都不亮;這條要的是「有亮著的語言」
        m.pop('lang', None)
        m['form'] = {'plat': '測試', 'f': []}
        m['ds'] = 'confirmed'
        m['apply'] = {'stage': 'fill', 'issues': [], 'session': 'board-check-lang', 'tab_id': '1',
                      'delivery': {'method': 'direct_upload'}, 'at': '2026-01-01T00:00:00'}
        m['approve'] = {'at': '2026-01-01T00:00:00', 'snap': {}}
    bd.set_fb(mut, live=board, by='board_check')
    return {'id': job['id']}


PRE['approved_lang_case'] = approved_lang_case
CHECKS.append((
    '上游:按下本來就亮著的語言,什麼都不變(不取消確認送出、不叫 agent 重填)',
    r"""
      var bad=[];
      document.querySelector('[data-tab="ship"]').click(); await T.resync();
      document.querySelectorAll('#app .cohead').forEach(function(h){if(!h.parentNode.open)h.click();}); await T.idle();
      var card=T.card(P.id); if(!card)return '可以投了找不到那張卡';
      var on=card.querySelector('.vd-b.lg.on'); if(!on)return '卡上沒有亮著的語言';
      on.click(); await T.idle();
      var m=(await T.state())[P.id]||{};
      if(!m.approve)bad.push('確認送出被取消了');
      if((m.apply||{}).stale)bad.push('標成要重填:'+m.apply.stale);
      if(m.lang)bad.push('寫進了他選的語言 '+m.lang+'(他沒換)');
      if(/語言切成/.test(T.snack()))bad.push('跳出「'+T.snack()+'」');
      return bad.join('；');
    """,
    'approved_lang_case',
))
# 代投狀態那幾條(卡上寫的下一步跟真實狀態一致、按鈕按下去資料真的跟著變):排在最後,種的資料不影響別條
# ── 代投狀態那幾條(規矩寫法一樣:會失敗的檢查)──
#
# 守的規矩:卡上、「這一頁要你處理的」、「🚀 填表進度」寫的狀態和下一步,跟看板資料真的狀態一致;
# 按鈕按下去,資料真的跟著變,復原也真的還原。
# 種資料用 PRE:直接改副本看板檔(board_doc.set_fb),再叫頁面跟上。挑示範看板最後面幾張,
# 這幾條排在全部檢查的最後,不影響別條。
import board_doc as bd

APPLY_PRE = {}
APPLY_CHECKS: list[tuple] = []

# 開啟「可以投了」、展開每一家、等某張卡畫出來
OPEN_SHIP = r"""
  async function openShip(id){
    await T.resync();
    document.querySelector('[data-tab="ship"]').click(); await T.idle();
    return await cardOf(id);
  }
  // 按了東西頁面會重畫、公司又收起來:每次要看卡之前先全部展開(檢查接著會看別家的卡)。
  // 一口氣全開,真實看板四百多家會讓頁面停住十幾秒、讀不到(#722),所以開一陣子就讓頁面喘口氣
  async function cardOf(id){
    var t=performance.now();
    for(const d of [].slice.call(document.querySelectorAll('#app .cogrp'))){
      if(!d.open)d.querySelector('summary').click();
      if(performance.now()-t>200){await T.frame(); t=performance.now();}
    }
    return await T.until(function(){return T.card(id);},5000);
  }
"""


def _seed(board, cards, extra=None):
    """cards:依序放到示範看板最後面幾張職缺上的標記(整筆換掉)。回 {'ids': [...]}。"""
    jobs = bd.load(board)['data']['jobs']
    ids = [j['id'] for j in jobs[::-1] if str(j['id']).startswith('http')][:len(cards)]

    def mut(fb):
        for i, c in zip(ids, cards):
            fb[i] = copy.deepcopy(c)
        if extra:
            extra(fb, ids)
    bd.set_fb(mut, live=board, by='board_check')
    return {'ids': ids}


def external_sent_case(board):
    """一張 agent 填好、頁面還在的卡,他改了答案(那一欄標著雇主網頁待重打),然後決定自己在外部投。"""
    def ans(fb, ids):
        bank = [e for e in fb.get('__ans__') or [] if e.get('k') != 'bc_ext']
        bank.append({'k': 'bc_ext', 'q': '外部送出檢查用', 'v': 'Yes', 'zh': '是', 'at': '2026-01-01'})
        fb['__ans__'] = bank
        box = [x for x in fb.get('__inbox__') or [] if x.get('id') != 'bc_ext']
        box.append({'id': 'bc_ext', 'at': '2026-01-01T00:00:00', 'from': '代投', 'msg': '填表沒完成:外部送出那張',
                    'need': '看卡上的原因', 'job': ids[0], 'n': 1})
        fb['__inbox__'] = box
    return _seed(board, [{
        'app': 'ship', 'resume_id': CHECK_RESUME, 'lang': 'zh',     # 標已投出要記寄出的是哪一份:沒挑履歷後台不收
        'form': {'plat': '測試', 'at': '2026-01-01', 'f': [{'q': 'Ext?', 'src': 'bank', 'k': 'bc_ext', 'refill': 1}]},
        'ds': 'parked',
        'apply': {'stage': 'fill', 'issues': [], 'session': 'bc-ext', 'tab_id': '5',
                  'at': '2026-01-01T00:00:00', 'delivery': {'method': 'direct_upload'}},
    }], ans)


APPLY_PRE['external_sent_case'] = external_sent_case
APPLY_CHECKS.append((
    '代投:按「📮 我已在外部送出」鎖表單時一起清掉「雇主網頁待重打」(不然之後每一張都記不進表單);復原放回來',
    OPEN_SHIP + r"""
      var id=P.ids[0], bad=[], c=await openShip(id); if(!c)return '找不到那張可投遞卡';
      var b=c.querySelector('[data-adv="sent"]'); if(!b)return '卡上沒有「📮 我已在外部送出」';
      b.click(); await T.idle();
      var m=(await T.state())[id]||{}, f=m.form||{};
      if(!f.lock)bad.push('表單沒鎖');
      if((f.f||[]).some(function(x){return x.refill;}))bad.push('鎖住的表單還標著雇主網頁待重打');
      var ib=function(st){return (st.__inbox__||[]).filter(function(x){return x.id==='bc_ext';})[0]||{};};
      if(!ib(await T.state()).done)bad.push('#11 他標了已在外部送出,這張之前的代投回報還算「要你處理」(卡上已經看不到原因)');
      var u=document.querySelector('#snack .snack-undo'); if(!u)bad.push('沒有復原');
      else{u.click(); await T.idle(); var st=await T.state(); m=st[id]||{}; f=m.form||{};
        if(m.app!=='ship'||f.lock)bad.push('復原後沒有回到可以投了');
        if(!(f.f||[]).some(function(x){return x.refill;}))bad.push('復原後「雇主網頁待重打」沒放回來');
        if(ib(st).done)bad.push('復原後那則回報沒回到還沒處理');}
      return bad.join('；');
    """,
    'external_sent_case',
))


def _filled(state='parked', **apply):
    """agent 填過的一張(投遞狀態 state,預設停著等你:頁面還在、答案都確認過,沒有答案欄,不會卡在等他確認)。"""
    a = {'stage': 'fill', 'issues': [], 'session': 'bc-s', 'tab_id': '5',
         'at': '2026-01-01T00:00:00', 'delivery': {'method': 'direct_upload'}}
    a.update(apply)
    return {'app': 'ship', 'ds': state, 'form': {'plat': '測試', 'at': '2026-01-01', 'f': []}, 'apply': a}


def profile_visuals_case(board):
    return _seed(board, [_filled(delivery={'method': 'platform_profile',
                                           'profile_url': 'https://platform.example/resume/one'})])


APPLY_PRE['profile_visuals_case'] = profile_visuals_case
APPLY_CHECKS.append((
    '確認送出畫面逐處列事實標記、全文與相鄰局部截圖',
    OPEN_SHIP + r"""
      var id=P.ids[0], original=window.fetch, bad=[];
      window.fetch=function(input,init){
        var request=original.apply(this,arguments);
        // 看板只在 /api/rev 的 rev 變了才重拿 /api/next:讓這次輪詢看到一個新 rev,注入的那份才會被拿去畫
        if(/^\/api\/rev(?:\?|$)/.test(String(input)))return request.then(async function(response){
          var v=await response.clone().json(); v.rev=String(v.rev)+'+check';
          return new Response(JSON.stringify(v),{status:response.status,headers:{'content-type':'application/json'}});});
        if(!/^\/api\/next(?:\?|$)/.test(String(input)))return request;
        return request.then(async function(response){
          if(!response.ok)return response;
          var data=await response.clone().json(), row=data[id];
          if(row&&row.view){
            var v=row.view, start=(v.shots||[]).length;
            v.shots=(v.shots||[]).concat([
              ['ev','test-round/before.png','平台履歷「測試段落」改前'],
              ['ev','test-round/after.png','平台履歷「測試段落」改後']]);
            v.line=(v.line||[]).concat([
              ['idle','測試段落：原稿沒在頁上一字不差找到',{sync:true}],
              ['idle','https://platform.example/resume/one：頁面內容有變動',{sync:true}],
              ['idle','改前：短文 → 改後：短文',{sync:true,full:'改前：完整舊文\n改後：完整新文'}],
              ['idle','',{sync:true,shot_indices:[start,start+1]}]]);
          }
          return new Response(JSON.stringify(data),{status:response.status,
            headers:{'content-type':'application/json'}});
        });
      };
      try{
        if(!await openShip(id))return '找不到那張可投遞卡';
        T.sync();
        var rows=await T.until(function(){var card=T.card(id); if(!card)return null;
          var found=[...card.querySelectorAll('.ap-st > .ap-sync-row')];
          return found.some(function(x){return x.textContent.includes('測試段落：')})?found:null;},8000);
        if(!rows)return '確認送出畫面沒有逐處紀錄';
        var title=rows.findIndex(function(x){return x.textContent.includes('測試段落：')});
        if(!rows[title].textContent.includes('原稿沒在頁上一字不差找到'))bad.push('沒有顯示事實標記');
        if(!rows[title+1].textContent.includes('https://platform.example/resume/one'))bad.push('沒有列出被比較的頁面');
        if(rows.some(function(row){return /成功|失敗|已同步|平台實際結果/.test(row.textContent)}))
          bad.push('改動清單寫了同步結果');
        var details=rows[title+2].querySelector('details.fold.ap-sync-detail');
        if(!details||details.open)bad.push('改前改後全文沒有預設收起');
        else{details.querySelector('summary').click();
          if(!details.open||!details.querySelector('pre').textContent.includes('完整新文'))bad.push('全文展不開');}
        var links=[...rows[title+3].querySelectorAll('a.ap-shot')];
        if(links.length!==2||!links[0].textContent.includes('改前')||!links[1].textContent.includes('改後'))
          bad.push('局部截圖沒有緊接這一處文字');
      }finally{window.fetch=original;T.sync();}
      return bad.join('；');
    """,
    'profile_visuals_case',
))
APPLY_CHECKS.append((
    '確認送出畫面能打開平台履歷的改前改後截圖',
    OPEN_SHIP + r"""
      var id=P.ids[0], original=window.fetch, bad=[];
      window.fetch=function(input,init){
        var request=original.apply(this,arguments);
        // 看板只在 /api/rev 的 rev 變了才重拿 /api/next:讓這次輪詢看到一個新 rev,注入的那份才會被拿去畫
        if(/^\/api\/rev(?:\?|$)/.test(String(input)))return request.then(async function(response){
          var v=await response.clone().json(); v.rev=String(v.rev)+'+check';
          return new Response(JSON.stringify(v),{status:response.status,headers:{'content-type':'application/json'}});});
        if(!/^\/api\/next(?:\?|$)/.test(String(input)))return request;
        return request.then(async function(response){
          if(!response.ok)return response;
          var data=await response.clone().json(), row=data[id];
          if(row&&row.view){
            row.view.shots=(row.view.shots||[]).concat([
              ['ev','test-round/shot-1.png','平台履歷「作品」改前'],
              ['ev','test-round/shot-2.png','平台履歷「作品」改後']]);
          }
          return new Response(JSON.stringify(data),{status:response.status,
            headers:{'content-type':'application/json'}});
        });
      };
      try{
        if(!await openShip(id))return '找不到那張可投遞卡';
        T.sync();
        var links=await T.until(function(){var card=T.card(id); if(!card)return null;
          var found=[...card.querySelectorAll('.ap-st a.ap-shot')].filter(function(a){
            return /平台履歷「作品」改[前後]/.test(a.textContent);});
          return found.length===2?found:null;},8000);
        if(!links)return '確認送出畫面沒有改前、改後兩張截圖連結';
        for(var i=0;i<2;i++){
          var url=new URL(links[i].href), file=url.searchParams.get('f');
          if(url.pathname!=='/api/evidence'||url.searchParams.get('u')!==id||
             file!=='test-round/shot-'+(i+1)+'.png')bad.push('截圖連結沒有指向這張卡的證據');
        }
      }finally{window.fetch=original; T.sync();}
      return bad.join('；');
    """,
    'profile_visuals_case',
))


def next_step_case(board):
    """可投遞裡幾張狀態各不同的卡,看卡上、「這一頁要你處理的」、「🚀 填表進度」、📣 回報講的一不一致。"""
    from chrome_door import GONE
    cards = [
        _filled('nopage', tab_id='', issues=['agent 的 Chrome 沒連上']),           # 0 沒填成、頁面也不在
        _filled('stale', stale='履歷換過了,網頁上傳的還是舊的,先讓 agent 重填'),     # 1 上傳的是舊檔
        _filled('gone', tab_id='', issues=[GONE], checked_by='agent'),             # 2 頁面不見了(舊資料還有 checked_by)
        {'app': 'ship', 'ds': 'nopage', 'apply': {'stage': 'fill', 'at': '2026-01-01T00:00:00',
                                                  'issues': ['agent 的 Chrome 沒連上']}},   # 3 第一次填就沒成,還沒有表單紀錄
        _filled(),                                                                  # 4 答案改過、網頁待重打
        dict(_filled('unsure', submit_fail={'at': '2026-01-01T00:00:00', 'problems': ['沒看到成功頁面'], 'clicked': True}),
             approve={'at': '2026-01-01T00:00:00', 'snap': {}}),                    # 5 送出結果不明
        _filled(),                                                                  # 6 真的填好了
        dict(_filled('nopage', tab_id=''), rm=1),                                   # 7 已經移除的
    ]

    def extra(fb, ids):
        bank = [e for e in fb.get('__ans__') or [] if e.get('k') != 'bc_step']
        bank.append({'k': 'bc_step', 'q': '下一步檢查用', 'v': 'Yes', 'zh': '是', 'at': '2026-01-01'})
        fb['__ans__'] = bank
        fb[ids[4]]['form']['f'] = [{'q': 'Step?', 'src': 'bank', 'k': 'bc_step', 'refill': 1}]
        box = [x for x in fb.get('__inbox__') or [] if not str(x.get('id', '')).startswith('bc_')]
        box += [{'id': 'bc_rm', 'at': '2026-01-01T00:00:00', 'from': '代投', 'msg': '填表沒完成:移除的那張',
                 'need': '看卡上的原因', 'job': ids[7], 'n': 1},
                {'id': 'bc_open', 'at': '2026-01-01T00:00:00', 'from': '代投', 'msg': '填表沒完成:還在的那張',
                 'need': '檢查用要你做的事', 'job': ids[0], 'n': 1}]
        fb['__inbox__'] = box
    return _seed(board, cards, extra)


APPLY_PRE['next_step_case'] = next_step_case
APPLY_CHECKS.append((
    '代投:卡上、「這一頁要你處理的」、「🚀 填表進度」、📣 回報講的狀態和下一步,跟卡片真的狀態一致',
    OPEN_SHIP + r"""
      var I=P.ids, bad=[]; if(!await openShip(I[6]))return '找不到那幾張可投遞卡';
      function card(i){return T.card(I[i]);}
      function refill(i){var m=card(i)&&card(i).querySelector('.ap-main'); return !!m&&m.getAttribute('data-runone')==='apply|'+I[i];}
      if(!refill(0))bad.push('#9 填表沒成、頁面也不在的卡,主按鈕不是「重填這張」');
      if(!refill(1))bad.push('#10 換過履歷的卡,主按鈕不是重填(卡上說要重填)');
      var c2=card(2)||{textContent:''};
      if(/填表卡住/.test(c2.textContent))bad.push('#17 頁面不見了的卡寫成「填表卡住」');
      if(/頁面在 agent 的 Chrome 裡/.test(c2.textContent))bad.push('#16 頁面不見了,卡上還寫「頁面在 agent 的 Chrome 裡」');
      if(!refill(2))bad.push('頁面不見了的卡(自動關著)主按鈕不是重填');
      var todo=document.querySelector('#app .todo');
      // 只要重填的(沒填成、頁面不見)是程式的事:卡上給重填,不列進要你處理(#446)
      if(!refill(3))bad.push('#8 第一次填就沒成(還沒有表單紀錄)的卡,主按鈕不是重填');
      [0,2,3].forEach(function(i){if(todo&&todo.querySelector('[data-todogo="'+CSS.escape(I[i])+'"]'))bad.push('#446 只要重填的卡(#'+i+')列進了「這一頁要你處理的」');});
      var fl=document.getElementById('filllistbar');
      function row(i){var b=fl&&fl.querySelector('[data-fillgo="'+CSS.escape(I[i])+'"]'); return b&&b.closest('.fl-row');}
      [[1,'換過履歷'],[4,'答案改過要重打'],[5,'送出沒確認成功']].forEach(function(x){var r=row(x[0]);
        if(!r)bad.push('#5 🚀 沒列「'+x[1]+'」那張'); else if(/填好了/.test(r.textContent))bad.push('#5 🚀 把「'+x[1]+'」的卡寫成填好了');});
      var r6=row(6); if(!r6||!/等你確認送出/.test(r6.textContent))bad.push('#5 真的填好的那張,🚀 沒寫「等你確認送出」('+(r6?r6.textContent:'沒列')+')');
      var r2=row(2); if(r2)bad.push('#446 🚀 把頁面不見了(只要重填)的卡單獨列出來,應該算在還沒填('+r2.textContent+')');
      var ib=document.getElementById('inboxbar');
      if(ib&&ib.querySelector('[data-ib="bc_rm"]'))bad.push('#11 已經移除的卡,舊回報還列在「要你處理」');
      var ro=ib&&ib.querySelector('[data-ib="bc_open"]');
      if(!ro)bad.push('還在的那張的回報沒列出來');
      else{var n=ro.textContent.split('檢查用要你做的事').length-1; if(n!==1)bad.push('#18 📣 回報展開後「你要做的」出現 '+n+' 次');}
      return bad.join('；');
    """,
    'next_step_case',
))




def fill_limit_case(board):
    """只開自動填表、上限 1 張:一張填好停著等他(已經滿了)、一張頁面不見了、一張新卡;
    舊卡(開啟當下就在的)兩張:一張還沒填過(按鈕要算它)、一張頁面不見了(按鈕不算它)。"""
    from chrome_door import GONE
    gone = _filled('gone', tab_id='', issues=[GONE])
    cards = [_filled(), gone, {'app': 'ship'}, {'app': 'ship'}, dict(gone)]

    def extra(fb, ids):
        # 開關先開好再種:開的那一刻伺服器會把當下在可投遞的卡記成舊卡;種完記號跟開關一致,之後不會再動
        fb['__auto__'] = {'since': '2026-01-01T00:00:00', 'skip': [ids[3], ids[4]], 'tried': [], 'seen': {},
                          'flow': {'auto_prep': False, 'auto_advance': False, 'auto_fill': True}}
    shot.flow(auto_fill=True, fill_max=1)
    return _seed(board, cards, extra)


APPLY_PRE['fill_limit_case'] = fill_limit_case
APPLY_CHECKS.append((
    '代投:自動填表停著的頁到上限時,卡上不寫「會自動填、會自動重填」而是給按鈕;「之前的 N 張也交給自動」寫幾張就交幾張',
    OPEN_SHIP + r"""
      var I=P.ids, bad=[];
      try{
        if(!await openShip(I[1]))return '找不到那幾張可投遞卡';
        var c1=await cardOf(I[1]), c2=await cardOf(I[2]);
        if(/會自動重填/.test(c1.textContent))bad.push('A2 停著等他看的頁已經到上限,頁面不見了的卡還寫「會自動重填」(自動流程不會排)');
        var m1=c1.querySelector('.ap-main'); if(!m1||m1.getAttribute('data-runone')!=='apply|'+I[1])bad.push('A2 到上限時,頁面不見了的卡沒有重填鈕');
        if(/排隊中/.test(c2.textContent))bad.push('A2 到上限時,新卡還寫「排隊中:會自動填這張」');
        var b=document.querySelector('#app [data-autotake="ship"]');
        if(!b)bad.push('#7 沒有「開自動前就在的 N 張也交給自動」');
        else{var n=+((b.textContent.match(/(\d+) 張/)||[])[1]);
          if(n!==1)bad.push('#7 按鈕寫 '+n+' 張(應該 1 張)');
          b.click(); await T.idle();
          var got=+((T.snack().match(/(\d+) 張/)||[])[1]);
          if(got!==n)bad.push('#7 按鈕寫 '+n+' 張,按了說交了 '+got+' 張');
          var A=(await T.state()).__auto__||{};
          if((A.skip||[]).indexOf(I[4])<0)bad.push('#7 按鈕沒算的那張(頁面不見了的舊卡)也被交給自動重填');
          T.press('#snack .snack-undo'); await T.idle();}
      }finally{""" + FLOW_OFF_JS + r"""}
      return bad.join('；');
    """,
    'fill_limit_case', {'fresh_page': True},
))


def hold_browser(board, seconds=20):
    """副本當成「全部同步」正在用 agent 的瀏覽器:自動流程把要填的排著、不開工,卡停在排隊的樣子讓檢查看。時間到自己收掉。"""
    import jobrun
    path = os.path.join(os.path.dirname(board), '.sync', 'sync_status.json')
    os.makedirs(os.path.dirname(path), exist_ok=True)
    held = subprocess.Popen([sys.executable, '-c', f'import os,sys,time;time.sleep({seconds});os.path.exists(sys.argv[2]) and os.remove(sys.argv[2])', 'job_fake.py', path])
    jobrun.write(path, {'phase': 'agent', 'pid': held.pid, 't0': time.time()})


def ask_auto_case(board):
    """頁面不見了、表單用到一條待確認答案的兩張卡,自動填表開著、排著還沒輪到:
    第 0 張自動重填會接手(算自動流程管的);第 1 張是改檔流程(客製)在接,不是自動重填。
    第 1 張的改檔記成「正在改」:自動流程只等、不會派工,檢查期間不管自動流程那一輪何時跑,卡的樣子都不變。"""
    from chrome_door import GONE
    hold_browser(board)
    shot.flow(auto_fill=True)

    def extra(fb, ids):
        fb['__ans__'] = [e for e in fb.get('__ans__') or [] if e.get('k') != 'zz_auto'] + [
            {'k': 'zz_auto', 'q': '自動測試', 'v': 'Yes', 'zh': '是', 'why': '測試用的推論', 'inf': '2026-01-01'}]
        for i in ids[:2]:
            fb[i]['form']['f'] = [{'q': 'Auto?', 'src': 'bank', 'k': 'zz_auto'}]
        a = fb[ids[1]]['apply']
        a['unmet'] = [{'quote': '履歷請控制在兩頁以內', 'file': 'cv.pdf', 'act': 'adapt'}]
        fb[ids[1]]['custom_docs'] = {'resume:r:zh': {
            'id': 'resume:r:zh', 'kind': 'resume', 'name': '履歷', 'auto': True, 'status': 'working',
            'feedbacks': [{'id': 'f1', 'auto': 'unmet', 'at': a['at'], 'text': '這家職缺要求:「履歷請控制在兩頁以內」'}]}}
        fb['__auto__'] = {'since': '2026-01-01T00:00:00', 'skip': [ids[1]], 'tried': [], 'seen': {},
                          'flow': {'auto_prep': False, 'auto_advance': False, 'auto_fill': True}}
    return _seed(board, [_filled('gone', tab_id='', issues=[GONE]), _filled('gone', tab_id='', issues=[GONE])], extra)


def decision_case(board):
    """卡住的一張:填表紀錄三種來源各一則、一頁沒逐處比(#807)。"""
    marks = [{'code': 'ENDED', 'source': '程式讀到', 'text': 'UI807-交件'},
             {'code': 'NO_AFTER', 'source': '程式沒比到', 'text': 'UI807-沒拍改後'},
             {'code': 'AGENT_STOPPED', 'source': 'agent 說的', 'text': 'UI807-agent 停下'}]
    changes = {'marks': marks, 'pages': [{'compared': False, 'reason': 'UI807-只有改前', 'page_url': 'https://jobs.example/apply'},
        {'compared': True, 'page_url': 'https://jobs.example/form', 'before_shot': 'UI768/before.png', 'after_shot': 'UI768/after.png',
         'changes': [{'before_parts': [], 'after_parts': ['UI768-改後的字']}]}]}
    card = _filled('stuck', issues=['agent 停下:UI807'], fill_changes=changes)
    card['form']['f'] = [{'q': 'UI438-密碼', 'src': 'skip', 'why': 'UI438-你自己設'}, {'q': 'UI438-Email', 'src': 'rz', 'v': 'a@jobs.example'}]
    return _seed(board, [card])


APPLY_PRE['decision_case'] = decision_case
APPLY_CHECKS.append((
    '代投卡第一層只有一個主按鈕,其他動作在 ⋯;填表紀錄每一則只掛來源標籤與則數,句子收在「看證據」(#807)',
    OPEN_SHIP + r"""
      var I=P.ids, bad=[];
      var c=await openShip(I[0]); if(!c)return '找不到那張可投遞卡';
      var shown=[].slice.call(c.querySelectorAll('button.stage-b,button.cust-b')).filter(function(b){
        return b.offsetParent&&!b.closest('.more-m')&&!b.closest('details:not([open])>:not(summary)');});
      if(shown.length!==1)bad.push('第一層該只有一個主按鈕,有 '+shown.length+' 個:'+shown.map(function(b){return b.textContent.trim();}).join('、'));
      var menu=c.querySelector('.more-m'); if(!menu||!/外部送出/.test(menu.textContent)||!/退回/.test(menu.textContent))bad.push('外部送出、退回沒收進 ⋯');
      var ev=c.querySelector('details.ev-fold'); if(!ev)return bad.concat(['卡上沒有「看證據」']).join('；');
      var head=ev.querySelector('summary').textContent;
      ['程式讀到 2','程式沒比到 2','agent 說的 1','看證據'].forEach(function(t){if(head.indexOf(t)<0)bad.push('看證據那一列沒寫「'+t+'」:'+head);});
      if(/UI807-/.test(head))bad.push('句子不該攤在第一層:'+head);
      ev.querySelector('summary').click(); await T.idle();
      ['UI807-交件','UI807-沒拍改後','UI807-agent 停下','UI807-只有改前'].forEach(function(t){if(ev.textContent.indexOf(t)<0)bad.push('看證據打開後少了「'+t+'」');});
      var change=[].slice.call(ev.querySelectorAll('.cfg-help')).filter(function(x){return x.textContent.indexOf('UI768-改後的字')>=0;})[0];
      var links=change?[].slice.call(change.querySelectorAll('a.ap-shot')).map(function(a){return a.textContent.trim()+'|'+new URL(a.href).searchParams.get('f');}).join(','):'沒有那一處改動';
      if(links!=='改前截圖|UI768/before.png,改後截圖|UI768/after.png')bad.push('改動旁邊沒有改前改後截圖:'+links);     // #768
      var left=c.querySelector('.fm-left');
      if(!left||!left.offsetHeight||!/1 欄：UI438-密碼（UI438-你自己設）/.test(left.textContent))bad.push('留給他填的那一欄沒寫在卡上:'+(left?left.textContent:'沒有那一行'));     // #438
      return bad.join('；');
    """,
    'decision_case', {'fresh_page': True},
))


APPLY_PRE['ask_auto_case'] = ask_auto_case
APPLY_CHECKS.append((
    '代投:頁面不見又有待確認答案,自動重填會接手的不給手動重填鈕、「要你處理」寫答案那件事;改檔流程在接的照樣給重填鈕',
    OPEN_SHIP + r"""
      var I=P.ids, bad=[];
      try{
        var N=await fetch('/api/next').then(function(r){return r.json();});
        var c=await openShip(I[0]); if(!c)return '找不到那張可投遞卡';
        if(!/1 條答案等你確認/.test((c.querySelector('.fm-line')||{}).textContent||''))bad.push('種下去的待確認答案沒出現在卡上');
        if(!/會自動重填/.test(c.textContent))bad.push('卡上沒寫會自動重填(這個檢查前提不成立)');
        if(c.querySelector('.ap-acts [data-runone^="apply|"]'))bad.push('自動重填會接手,卻還給手動「讓 agent 重填這張」');
        var t0=(N[I[0]].view||{}).todo||'';
        if(!/1 條答案等你確認/.test(t0)||/重填/.test(t0))bad.push('自動重填會接手的卡,「要你處理」該寫答案那件事,不寫沒有鈕可按的重填,是「'+t0+'」');
        var d=await cardOf(I[1]); if(!d)return '找不到第二張可投遞卡';
        if(!/改檔/.test(d.textContent)&&!/客製|自動改檔/.test(d.textContent))bad.push('第二張卡上沒寫改檔流程在接(這個檢查前提不成立)');
        if(/會自動重填/.test(d.textContent))bad.push('第二張卡該是改檔在接,不是自動重填(這個檢查前提不成立)');
        if(!d.querySelector('.ap-acts [data-runone^="apply|"]'))bad.push('接手的是改檔流程不是自動重填,卻不給手動「讓 agent 重填這張」(跟沒有待確認答案的同類卡規則不同)');
        var t1=(N[I[1]].view||{}).todo||'';
        if(!/1 條答案等你確認/.test(t1)||/重填/.test(t1))bad.push('改檔流程在接的卡,「要你處理」該寫答案那件事,不寫要重填(沒有待確認答案的同類卡也是這樣),是「'+t1+'」');
      }finally{""" + FLOW_OFF_JS + r"""}
      return bad.join('；');
    """,
    'ask_auto_case', {'fresh_page': True},
))


def closed_tab_case(board):
    """送出排在後台(#407 R8):按了確認送出就關掉看板分頁,時間到照樣送;8 秒內在另一個分頁取消確認,就不送。
    種兩張停著等你的卡。"""
    shot.flow()
    return _seed(board, [_filled(), _filled()])


APPLY_PRE['closed_tab_case'] = closed_tab_case
APPLY_CHECKS.append((
    '幫你填表:確認送出後馬上關掉分頁,8 秒後後台照樣送;8 秒內從別的分頁取消確認就不送',
    OPEN_SHIP + r"""
      var I=P.ids, bad=[]; if(!await openShip(I[0]))return '找不到那張可投遞卡';
      var c=await cardOf(I[0]), ap=c&&c.querySelector('[data-approve]');
      if(!ap)return '第一張沒有「✅ 確認送出」';
      ap.click(); await T.idle();
      if(!/幾秒後/.test((await cardOf(I[0])).textContent))bad.push('確認之後卡上沒寫幾秒後開始送出');
      // 分頁關掉:這一頁不再做任何事,只等後台(副本跑 job_fake)把它送出去
      if(!await T.until(async function(){return ((await T.state())[I[0]]||{}).app==='sent';},25000))
        bad.push('確認之後分頁沒動,時間到後台沒有送出(ds='+((await T.state())[I[0]]||{}).ds+')');
      // 另一張:確認後馬上由「另一個分頁」(直接打後台)取消確認,時間到不送
      var c2=await cardOf(I[1]), ap2=c2&&c2.querySelector('[data-approve]');
      if(!ap2)return bad.concat('第二張沒有「✅ 確認送出」').join('；');
      ap2.click(); await T.idle();
      var r=await T.save([{u:I[1],ev:'unconfirm'}]);
      if((r.rejected||[]).length)bad.push('另一個分頁取消確認被擋:'+r.rejected[0].msg);
      if(!await T.stays(async function(){return ((await T.state())[I[1]]||{}).app!=='sent';},9500))bad.push('取消確認之後時間到還是送出了');
      return bad.join('；');
    """,
    'closed_tab_case', {'fresh_page': True},
))


def closed_posting_case(board):
    """兩張可投遞卡,agent 去填時發現職缺關了或換了(要你處理:不投就移除)。"""
    shot.flow()
    block = {'kind': 'posting', 'text': '這個網址上的職缺已經關了或換成別的'}
    return dict(_seed(board, [_filled('stuck', block=block), _filled('stuck', block=block)]), said=block['text'])


APPLY_PRE['closed_posting_case'] = closed_posting_case
APPLY_CHECKS.append((
    '可投遞:要你處理的好幾張都是職缺關了,一顆鈕一起移除;已移除那一頁按「放回」整批回來',
    OPEN_SHIP + r"""
      var I=P.ids, bad=[]; if(!await openShip(I[0]))return '找不到那兩張可投遞卡';
      for(var k=0;k<I.length;k++){var pc=await cardOf(I[k]);
        if(!pc||pc.textContent.indexOf(P.said)<0)bad.push(I[k]+' 卡上沒照填表 agent 的原話寫職缺怎麼了');}
      T.press('#app .todo [data-todorm]'); await T.idle();
      var s=await T.state(), day=(s[I[0]]||{}).rm;
      I.forEach(function(id){if(!(s[id]||{}).rm)bad.push('按了「全部移除」,'+id+' 沒進已移除');});
      if(!day)return bad.join('；');
      document.querySelector('[data-tab="rm"]').click(); await T.idle();
      T.press('#app [data-rmback="'+day+'"]'); await T.idle();
      s=await T.state();
      I.forEach(function(id){if((s[id]||{}).rm)bad.push('按了「放回」,'+id+' 還在已移除');});
      document.querySelector('[data-tab="none"]').click();
      return bad.join('；');
    """,
    'closed_posting_case', {'fresh_page': True},
))


def busy_buttons_case(board):
    """一張 agent 正在填、一張送出結果不明(用到一條答案):離開流程、換履歷/語言的按鈕要停用、寫原因(修正 11、14)。"""
    shot.flow()
    running = _filled()     # 「正在填」種不住(沒有真的一輪在跑,伺服器會收尾):檢查裡讓下一步說它正在填,驗看板照下一步畫
    unsure = dict(_filled('unsure', submit_fail={'at': '2026-01-01T00:00:00', 'problems': ['沒看到成功頁面'], 'clicked': True}),
                  approve={'at': '2026-01-01T00:00:00', 'snap': {}})
    unsure['form'] = {'plat': '測試', 'at': '2026-01-01', 'f': [{'q': 'Busy?', 'src': 'bank', 'k': 'bc_busy'}]}

    def ans(fb, ids):
        bank = [e for e in fb.get('__ans__') or [] if e.get('k') != 'bc_busy']
        bank.append({'k': 'bc_busy', 'q': '送出結果不明那張在用', 'v': 'Yes', 'zh': '是', 'at': '2026-01-01'})
        fb['__ans__'] = bank
    # 換檔(上傳客製版、改回原始檔)也要停用(#338:正在送出時換了檔,送出去的是頁上的舊檔)。
    # 正在送出種不住(沒有真的一輪在送,伺服器會收尾成送出結果不明),後台那一邊由單元測試釘住
    unsure['custom_file'] = 'custom/bc-busy.pdf'
    return _seed(board, [running, unsure], ans)


APPLY_PRE['busy_buttons_case'] = busy_buttons_case
APPLY_CHECKS.append((
    '幫你填表:agent 正在做、送出結果不明時,退回/移除/出錯了/👎/外部送出/換履歷語言/客製或上傳自己的檔/改回原始檔的按鈕停用並寫原因;送出結果不明那張在用的答案先不給改',
    OPEN_SHIP + r"""
      var I=P.ids, bad=[], of=window.fetch, N=null;
      function json(v){return new Response(JSON.stringify(v),{status:200,headers:{'Content-Type':'application/json'}});}
      // 輪詢每次都當成卡變了(去拿下一步);下一步裡正在填的那張照實說忙(伺服器上種不住,見上面)
      window.fetch=function(u){var s=String(u);
        if(/\/api\/rev/.test(s))return of.apply(this,arguments).then(function(r){return r.json();}).then(function(v){v.rev='bc'+Date.now(); return json(v);});
        if(/\/api\/next/.test(s))return of.apply(this,arguments).then(function(r){return r.json();}).then(function(n){
          n[I[0]]=Object.assign({},n[I[0]],{busy:'Agent 正在做,等它做完'}); N=n; return json(n);});
        return of.apply(this,arguments);};
      try{
      if(!await openShip(I[0]))return '找不到那張可投遞卡';
      T.sync(); await T.until(function(){return N;},5000); await T.idle(); await cardOf(I[0]);
      if(!N)return '輪詢沒有去拿每張卡的下一步';
      var SEL='[data-back],[data-rm="1"],[data-err],.fb-b[data-s="dislike"],.fb-b[data-s="meh"],[data-adv="sent"],.vd-b[data-vd],.vd-b.lg,'+
        '[data-cust-open],[data-cust-action="accept"],[data-cust-action="clear"]:not([data-cust-orphan])';
      [[I[0],'#11 agent 正在做'],[I[1],'#14 送出結果不明']].forEach(function(x){
        var c=T.card(x[0]), want=(N[x[0]]||{}).busy; if(!c){bad.push(x[1]+':找不到卡'); return;}
        if(!want){bad.push(x[1]+':下一步沒說這張忙'); return;}
        if(!c.querySelector('[data-cust-open]'))bad.push(x[1]+':卡上沒有「要客製 / 上傳自己的客製版」');
        [].slice.call(c.querySelectorAll(SEL)).forEach(function(b){
          if(!b.disabled)bad.push(x[1]+':「'+b.textContent.trim()+'」還按得下去');
          else if((b.title||'')!==want)bad.push(x[1]+':「'+b.textContent.trim()+'」停用的原因跟下一步不一樣('+(b.title||'')+' / '+want+')');});});
      var st0=JSON.stringify((await T.state())[I[1]]);
      var r=T.card(I[1]).querySelector('[data-rm="1"]'); if(r){r.disabled=false; r.click(); await T.idle();}   // 舊按鈕硬按也不動
      if(JSON.stringify((await T.state())[I[1]])!==st0)bad.push('#14 送出結果不明的卡硬按移除,卡還是被改了');
      var ad=document.querySelector('#app .ans-d'); if(ad&&!ad.open){ad.querySelector('summary').click(); await T.idle();}
      var row=document.querySelector('#app .ansrow[data-k="bc_busy"]');
      if(row){if(!row.open){row.querySelector('summary').click(); await T.idle();}
        var box=row.querySelector('[data-ansf="v"],[data-ansf="zh"]');
        if(!box||!box.readOnly)bad.push('#14 送出結果不明那張在用的答案還能改');}
      else bad.push('找不到那一條答案');
      }finally{window.fetch=of; T.sync(); await T.idle();}
      return bad.join('；');
    """,
    'busy_buttons_case', {'fresh_page': True},
))


def approve_window_case(board):
    """一張填好、可以確認送出的卡;一張已經確認過、還停在可以投了的卡。"""
    shot.flow()
    return _seed(board, [_filled(), dict(_filled('confirmed'), approve={'at': '2026-01-01T00:00:00', 'snap': {}})])


APPLY_PRE['approve_window_case'] = approve_window_case
APPLY_CHECKS.append((
    '代投:按了確認送出的 8 秒內(還能復原)卡上不給「▶ 送出」;從可以投了退回,之前的確認一起作廢(復原放回來)',
    OPEN_SHIP + r"""
      var I=P.ids, bad=[]; if(!await openShip(I[0]))return '找不到那張可投遞卡';
      var ap=T.card(I[0]).querySelector('[data-approve]'); if(!ap||ap.disabled)return '填好的那張按不了確認送出';
      ap.click(); await T.idle();
      var c=await cardOf(I[0]);
      if(!c)bad.push('按了確認送出之後找不到那張卡');
      else if(c.querySelector('[data-applysubmit]'))bad.push('#13 確認後 8 秒內卡上就有「▶ 送出」(時間到後台會自己開始送,他照著按反而撞上)');
      else if(!/幾秒後/.test(c.textContent))bad.push('確認後卡上沒寫幾秒後開始送出(排在後台的)');
      var li=document.querySelector('#app .todo [data-todogo="'+CSS.escape(I[0])+'"]');
      if(li&&/▶ 送出/.test(li.closest('li').textContent))bad.push('#13 確認後 8 秒內「這一頁要你處理的」叫他按「▶ 送出」');
      T.press('#snack .snack-undo'); await T.idle();
      if(((await T.state())[I[0]]||{}).approve)bad.push('按了復原,確認還在');
      var y=await cardOf(I[1]), bk=y&&y.querySelector('[data-back="ready"]');
      if(!bk)bad.push('找不到「← 退回『待你決定』」');
      else{bk.click(); await T.idle();
        var m=(await T.state())[I[1]]||{};
        if(m.approve)bad.push('#15 從可以投了退回,之前的「確認送出」還留著(再推回來就直接是「▶ 送出」)');
        T.press('#snack .snack-undo'); await T.idle(); m=(await T.state())[I[1]]||{};
        if(m.app!=='ship'||!m.approve)bad.push('退回後按復原,沒回到可以投了、確認也沒回來');}
      return bad.join('；');
    """,
    'approve_window_case', {'fresh_page': True},
))


def confirm_next_case(board):
    """一張填好的卡,用到一條你改了中文、英文還沒照著重翻的答案(卡上給灰掉的確認鈕,不是「答案等你確認」)。"""
    shot.flow()     # 自動流程關著:不然它會自己去重翻
    def ans(fb, ids):
        bank = [e for e in fb.get('__ans__') or [] if e.get('k') != 'bc_wait']
        bank.append({'k': 'bc_wait', 'q': '等你確認那條', 'v': 'Yes', 'zh': '是', 'at': '2026-01-01', 'tr': 1})
        fb['__ans__'] = bank
    card = _filled()
    card['form'] = {'plat': '測試', 'at': '2026-01-01', 'f': [{'q': 'Wait?', 'src': 'bank', 'k': 'bc_wait'}]}
    return _seed(board, [card], ans)


APPLY_PRE['confirm_next_case'] = confirm_next_case
APPLY_CHECKS.append((
    '確認送出照下一步畫:還不能確認的卡,確認鈕灰掉、寫的原因就是後台下一步那一句;在看板外改好了,不重新整理就變成按得下去(#341)',
    OPEN_SHIP + r"""
      var I=P.ids, bad=[];
      async function nextOf(id){return (await (await fetch('/api/next')).json())[id]||{};}
      function btn(){var c=T.card(I[0]); return c&&c.querySelector('[data-approve]');}
      if(!await openShip(I[0]))return '找不到那張可投遞卡';
      var n=await nextOf(I[0]), ap=btn();
      if(!/重翻/.test(n.confirm||''))bad.push('下一步沒說答案還沒重翻('+n.confirm+')');
      if(!ap||!ap.disabled||ap.title!==n.confirm)bad.push('確認鈕沒照下一步灰掉、寫原因('+(ap?ap.title:'沒有確認鈕')+')');
      // 背景把那條答案翻好了(看板外改的):這一頁不重新整理,輪詢拿到新的下一步就照著畫
      var bank=((await T.state()).__ans__||[]).map(function(e){if(e.k!=='bc_wait')return e; var x=Object.assign({},e); delete x.tr; return x;});
      await T.put('__ans__',bank);
      T.sync();
      if(!await T.until(async function(){await cardOf(I[0]); var b=btn(); return b&&!b.disabled;},8000))
        bad.push('答案在看板外翻好了,卡上確認鈕還是灰的('+((btn()||{}).title||'')+';下一步:'+(await nextOf(I[0])).confirm+')');
      return bad.join('；');
    """,
    'confirm_next_case', {'fresh_page': True},
))


# 已送出三種來源、送出結果不明(#303):「沒送成」只給 agent 送出的,「退回」只給外部送出、平台對帳的,
# 有結果的照舊(沒錄取、沒下文給再投一次);送出結果不明的卡「確認沒送出」「其實送出了」並排
SENT_AT = '2026-01-02'
UNSURE_FAIL = {'at': '2026-01-01T00:00:00', 'problems': ['沒看到成功頁面'], 'clicked': True}


def _sent(by, **more):
    m = {'app': 'sent', 'ds': 'sent', 'sent_by': by, 'sent_at': SENT_AT,
         'form': {'plat': '測試', 'at': '2026-01-01', 'f': [], 'lock': 1}}
    if by == 'agent':
        m['apply'] = {'stage': 'fill', 'issues': [], 'session': 'bc-s', 'tab_id': '', 'at': '2026-01-01T00:00:00',
                      'delivery': {'method': 'direct_upload'},
                      'sent': {'at': SENT_AT + 'T00:05:00', 'text': '已收到申請(檢查用)'}}
    if by == 'platform':
        m['sent_rec'] = 'board-check.example:bc:' + SENT_AT
    m.update(more)
    return m


def sent_sources_case(board):
    """0 agent 送出、1 外部送出、2 平台對帳(都還在等回音);3 agent 送出、沒錄取;4 平台對帳、沒下文;5 agent 送出、面試中;
    6 送出結果不明、頁還在;7 送出結果不明、頁不在了。"""
    shot.flow()
    # 挑得出履歷:按「其實送出了」時後台會補記寄出的是哪一份(sent_v),復原照樣要准。
    # 以前沒釘,記不記要看同一組前面跑過哪幾條有沒有在那張職缺留下寄出那份的紀錄:單跑這一條(--only)挑不出、不記;
    # 分組跑時,同一組前面有那幾條就記得出,復原就被擋
    unsure = dict(_filled('unsure', submit_fail=dict(UNSURE_FAIL)), approve={'at': '2026-01-01T00:00:00', 'snap': {}},
                  resume_id=CHECK_RESUME)
    cards = [_sent('agent'), _sent('manual'), _sent('platform'),
             _sent('agent', oc='rej', oc_at={'rej': '2026-01-05'}), _sent('platform', oc='ghost', oc_at={'ghost': '2026-01-20'}),
             _sent('agent', oc='iv', oc_at={'iv': '2026-01-06'}),
             unsure, copy.deepcopy(unsure)]
    cards[7]['apply']['tab_id'] = ''
    return _seed(board, cards)   # 沒送成之後自動填表開著會排隊:卡上照下一步畫,下一步那一半在 tests/test_next_step.py


# 切到某一頁、展開每一家;每張卡在哪一頁看它自己的 app;按鈕用 window.confirm 問的那一句收下來
SENT_JS = OPEN_SHIP + r"""
  async function openTab(tab,id){await T.resync(); document.querySelector('[data-tab="'+tab+'"]').click(); await T.idle();
    return await cardOf(id);}
  function canon(v){if(Array.isArray(v))return v.map(canon);
    if(v&&typeof v==='object'){var o={}; Object.keys(v).sort().forEach(function(k){o[k]=canon(v[k]);}); return o;} return v;}
  // 比的是存檔會留下的樣子(空字串、空陣列、空物件都算沒有,跟後台 delivery_state.lean 同一個意思)
  function lean(v){if(v===null||v===undefined||v==='')return null; if(Array.isArray(v))return v.length?v:null;
    if(typeof v==='object'){var o={},n=0; Object.keys(v).forEach(function(k){var x=lean(v[k]); if(x!==null){o[k]=x;n++;}}); return n?o:null;} return v;}
  function same(a,b){return JSON.stringify(canon(lean(a)))===JSON.stringify(canon(lean(b)));}
  // 哪幾欄不一樣(失敗時講出來)
  function diff(a,b){a=a||{}; b=b||{}; return Object.keys(Object.assign({},a,b)).filter(function(k){return !same(a[k],b[k]);}).map(function(k){
    return k+':'+String(JSON.stringify(canon(a[k]))).slice(0,80)+' → '+String(JSON.stringify(canon(b[k]))).slice(0,80);}).join(',');}   // 少一欄時 stringify 回 undefined
  var ASKED=[], ANSWER=true, _confirm=window.confirm;
  function stubConfirm(){window.confirm=function(m){ASKED.push(String(m)); return ANSWER;};}
  function unstubConfirm(){window.confirm=_confirm;}
"""


APPLY_PRE['sent_sources_case'] = sent_sources_case
APPLY_CHECKS.append((
    '幫你填表:「沒送成」只在 agent 送出的已送出卡(外部送出、平台對帳的照舊「退回」,有結果的照舊);先跳確認、取消不動;'
    '確定後回到還沒填、證據收進投遞歷史、卡上多一行「第 2 次投遞」、自動流程會排;復原整張放回',
    SENT_JS + r"""
      var I=P.ids, bad=[];
      stubConfirm();
      try{
        if(!await openTab('sent',I[0]))return '已投出找不到 agent 送出的那張';
        function has(i,sel){var c=T.card(I[i]); return !!(c&&c.querySelector(sel));}
        [[0,'agent 送出、等回音',true,false,false],[1,'外部送出、等回音',false,true,false],[2,'平台對帳、等回音',false,true,false],
         [3,'agent 送出、沒錄取',false,false,true],[4,'平台對帳、沒下文',false,false,true],[5,'agent 送出、面試中',false,false,false]].forEach(function(x){
          if(!T.card(I[x[0]])){bad.push(x[1]+':已投出找不到這張'); return;}
          if(has(x[0],'[data-undosent]')!==x[2])bad.push(x[1]+(x[2]?':沒有「沒送成」':':不該有「沒送成」'));
          if(has(x[0],'[data-back]')!==x[3])bad.push(x[1]+(x[3]?':沒有「退回」':':不該有「退回」'));
          if(has(x[0],'[data-again]')!==x[4])bad.push(x[1]+(x[4]?':沒有「再投一次」':':不該有「再投一次」'));});
        var before=(await T.state())[I[0]], b=T.card(I[0]).querySelector('[data-undosent]');
        if(!b)return bad.join('；');
        ANSWER=false; b.click(); await T.idle();
        if(!ASKED.length)bad.push('按「沒送成」沒有先跳確認');
        else if(!/當時看到了已收到申請的頁面,確定沒送成/.test(ASKED[0]))bad.push('確認的那一句不對:'+ASKED[0]);
        if(!same((await T.state())[I[0]],before))bad.push('確認時按取消,卡還是被改了');
        ANSWER=true; b=(await openTab('sent',I[0])).querySelector('[data-undosent]'); b.click(); await T.idle();
        var st=await T.state(), m=st[I[0]]||{}, h=(m.history||[]).slice(-1)[0]||{};
        if(m.app!=='ship'||m.ds)bad.push('沒送成之後不是回到可以投了、還沒填:'+m.app+'/'+m.ds);
        ['sent_at','sent_by','apply'].forEach(function(k){if(k in m)bad.push('沒送成之後還留著 '+k);});
        if((m.form||{}).lock)bad.push('沒送成之後表單還鎖著(重填時記不進去)');
        if(h.event!=='undo_sent')bad.push('投遞歷史沒多一筆沒送成:'+JSON.stringify(h).slice(0,80));
        else if(!((h.apply||{}).sent||{}).text)bad.push('agent 當時的送出證據沒收進投遞歷史');
        var u=document.querySelector('#snack .snack-undo'); if(!u)bad.push('沒送成沒有復原');
        else{u.click(); await T.idle(); var back=(await T.state())[I[0]]; if(!same(back,before))bad.push('按了復原,卡沒回到按之前的樣子('+diff(before,back)+')');}
        // 再按一次(不復原),看它在可以投了長什麼樣子
        b=(await openTab('sent',I[0])).querySelector('[data-undosent]'); if(!b)return bad.concat('復原後已投出的卡上沒有「沒送成」').join('；');
        b.click(); await T.idle(); st=await T.state();
        var c=await openTab('ship',I[0]);
        if(!c)bad.push('沒送成之後「可以投了」找不到這張');
        else if(!/第 2 次投遞/.test(c.textContent)||!/沒送成/.test(c.textContent))bad.push('卡上沒有「第 2 次投遞 · …沒送成」那一行');
      }finally{unstubConfirm();}
      return bad.join('；');
    """,
    'sent_sources_case', {'fresh_page': True},
))
APPLY_CHECKS.append((
    '幫你填表:正在送出時「幫你填表」那一列沒有 ⏸ 暫停(凍在按下送出的半路他查不到送出去沒有);正在填表時有',
    r"""
      var of=window.fetch, fake=null, bad=[];
      window.fetch=function(u){var p=of.apply(this,arguments);
        if(fake&&String(u).indexOf('/api/rev')===0)return p.then(function(r){return r.json();}).then(function(v){
          v.apply=fake; return new Response(JSON.stringify(v),{status:200,headers:{'Content-Type':'application/json'}});});
        return p;};
      function bar(){return document.getElementById('applybar');}
      function has(sel){var b=bar(); return !!(b&&b.querySelector(sel));}
      try{
        document.querySelector('[data-tab="ship"]').click(); await T.idle();
        var t0=Date.now()/1000-60;
        fake={phase:'run',running:true,stage:'submit',n:1,done:0,t0:t0,which:'測試卡'};
        if(!await T.until(function(){T.sync(); return has('[data-runctl="apply:stop"]');},6000))bad.push('正在送出:那一列沒有 ⏹ 停止');
        else if(has('[data-runctl="apply:pause"]'))bad.push('正在送出:那一列還有 ⏸ 暫停');
        fake={phase:'run',running:true,stage:'fill',n:1,done:0,t0:t0,which:'測試卡'};
        if(!await T.until(function(){T.sync(); return has('[data-runctl="apply:pause"]');},6000))bad.push('正在填表:那一列沒有 ⏸ 暫停');
      } finally {
        window.fetch=of; fake=null; await T.resync();
      }
      return bad.join('；');
    """,
))


def rest_buttons_case(board):
    """每顆按鈕按一遍的其餘那幾顆(#407 R10):0 你已確認、1 已投出面試中有一件要你做的事(加一則回報)、
    2 標「普通」超過一個月;自動查應徵進度開著但停著(ego 沒開)。"""
    import board_doc as bd
    shot.flow(replies_at='23:59')
    todo = {'items': [{'id': 'bc_todo', 'kind': 'interview', 'date': SENT_AT, 'src': '信箱', 'todo': '回信約面試時間'}]}

    def extra(fb, ids):
        fb['__inbox__'] = [x for x in fb.get('__inbox__') or [] if x.get('id') != 'bc_go'] + [
            {'id': 'bc_go', 'job': ids[1], 'msg': '看板檢查用的回報', 'at': '2026-01-01'}]
        fb['__auto__'] = dict(fb.get('__auto__') or {}, blocked='ego 瀏覽器沒開')
    out = _seed(board, [dict(_filled('confirmed'), approve={'at': '2026-01-01T00:00:00', 'snap': {}, 'round': '2026-01-01T00:00:00'}),
                        _sent('manual', oc='iv', oc_at={'iv': SENT_AT}, replies=todo), {'s': 'meh'}], extra)
    # 2 號:進板超過一個月;職缺說明裡有「remote」,卡上一定有「遠端」標籤可以按
    bd.set_data(lambda d, _fb: [j.update(added='2025-01-01', note=(j.get('note') or '') + ' remote')
                                for j in d['jobs'] if j['id'] == out['ids'][2]], live=board)
    return out


APPLY_PRE['rest_buttons_case'] = rest_buttons_case
APPLY_CHECKS.append((
    '每顆按鈕按一遍(其餘的):取消確認、做好了、標籤篩選、找類似的、去看那張卡、準備面試、放太久的普通收掉、清掉條件、'
    '面試題庫新增與清掉搜尋、自動停著去檢查、版本更新與現在檢查、貼網址加入、複製 prompt、客製差異與開始客製',
    OPEN_SHIP + r"""
      var I=P.ids, bad=[], of=window.fetch;
      async function tab(k,id){document.querySelector('#tabs [data-tab="'+k+'"]').click(); await T.idle(); if(id)await cardOf(id); await T.frame();}
      function q(k){var x=document.getElementById('q'); if(!document.getElementById('filterbox').offsetParent)document.getElementById('ftog').click();
        x.value=k; x.dispatchEvent(new Event('input',{bubbles:true}));}
      try{
        // 取消確認(你已確認的那張)
        await openShip(I[0]); T.press('[data-unapprove]',await cardOf(I[0])); await T.idle();
        if(((await T.state())[I[0]]||{}).ds!=='parked')bad.push('按了取消確認,卡沒回到停著等你');
        // 已投出:要你做的事「做好了」、「🎤 準備面試」
        await tab('sent',I[1]); T.press('[data-rpdone]',T.card(I[1])); await T.idle();
        if(!(((await T.state())[I[1]]||{}).replies.items[0]||{}).done)bad.push('按了做好了,那件事沒收掉');
        await tab('sent',I[1]); T.press('[data-ivgo]',T.card(I[1])); await T.idle();
        if(!document.querySelector('.tab.on[data-tab="iv"]'))bad.push('按了準備面試沒到「🎤 面試準備」');
        // 面試題庫:新增題目(打開編輯)、搜尋後清掉
        T.press('[data-ivnew]'); await T.idle();
        var x=document.querySelector('#rzmodal .rzm-x'); if(x)x.click(); await T.idle();
        q('zz-不會有的字'); await T.frame(); T.press('[data-ivclr]'); await T.frame();
        if(document.getElementById('q').value)bad.push('按了清掉搜尋,搜尋框還有字');
        // 回報「去看那張卡」
        T.press('#inboxbar [data-inboxgo="'+I[1]+'"]'); await T.idle();
        if(!T.card(I[1]))bad.push('按了去看那張卡,畫面上沒有那張');
        // 自動停著 → 去檢查(⚙ 設定)
        await tab('sent'); T.press('[data-gocfg]'); await T.idle();
        if(!document.querySelector('.tab.on[data-tab="cfg"]'))bad.push('按了去檢查沒到設定頁');
        // 版本:有新版時「更新到…」(副本不更新,照實講);沒新版時「現在檢查」
        window.fetch=function(u,o){if(String(u).indexOf('/api/update')===0&&!(o&&o.method==='POST'))
          return Promise.resolve(new Response(JSON.stringify({current:'1.0',latest:'9.9',new:true}),{status:200}));
          return of.apply(this,arguments);};
        await tab('none'); await tab('cfg');
        var up=await T.until(function(){return document.querySelector('[data-cfupdate]');},8000);
        if(!up)bad.push('有新版時沒有「更新到」'); else{T.press('[data-cfupdate]'); await T.idle();}
        window.fetch=of; await tab('none'); await tab('cfg');
        if(!await T.until(function(){return document.querySelector('[data-cfupcheck]');},8000))bad.push('沒有新版時沒有「現在檢查」');
        else{T.press('[data-cfupcheck]'); await T.idle();}
        // 「普通」那張卡上的標籤(只看這個標籤)、「🔎 找類似的」(加進指名要找的,復原拿掉)
        await tab('meh',I[2]);
        if(T.press('[data-f="遠端"]',T.card(I[2])).getAttribute('data-f')!=='遠端'||!document.querySelector('[data-f="遠端"].on'))
          bad.push('按了「遠端」標籤沒有只看這個標籤');
        document.getElementById('facetf').click(); await T.frame();
        var nseed=((await T.state()).__seeds__||[]).length;
        T.press('[data-seed]',T.card(I[2])); await T.idle();
        if(((await T.state()).__seeds__||[]).length!==nseed+1)bad.push('按了找類似的,指名要找的沒多一個');
        T.press('#snack.on .snack-undo'); await T.idle();
        if(((await T.state()).__seeds__||[]).length!==nseed)bad.push('找類似的按復原,指名要找的沒拿掉');
        // 放太久的「普通」一次收掉,復原
        await tab('meh'); T.press('[data-mehrm]'); await T.idle();
        if(!((await T.state())[I[2]]||{}).rm)bad.push('按了收掉,放太久的普通沒進已移除');
        T.press('#snack.on .snack-undo'); await T.idle();
        if(((await T.state())[I[2]]||{}).rm)bad.push('收掉之後按復原,那張還在已移除');
        // 篩到沒有卡:清掉條件
        await tab('none'); q('zz-不會有的字'); await T.frame();
        T.press('[data-clearall]'); await T.frame();
        if(document.getElementById('q').value)bad.push('按了清掉條件,搜尋框還有字');
        // 貼網址加入:沒貼網址就講要貼
        await T.until(function(){return document.querySelector('[data-addurls]');},5000);
        T.press('[data-addurls]'); await T.frame();
        if(!/先貼職缺網址/.test(T.snack()))bad.push('沒貼網址按加入,沒講要先貼網址');
        // prompt 預覽:複製
        T.press('[data-pvopen]'); await T.idle();
        T.press('[data-pvcopy]'); await T.idle();
        x=document.querySelector('#rzmodal .rzm-x'); if(x)x.click();
        // 客製:打開勾選視窗、看差異(沒有客製版時講讀不到)、開始客製
        await openShip(I[0]); T.press('[data-cust-open]',await cardOf(I[0])); await T.idle();
        var st=await T.until(function(){return document.querySelector('#rzmodal [data-customize-start]');},8000);
        if(!st)bad.push('客製視窗沒有「開始客製勾選的檔」');
        else if(!st.disabled){T.press('#rzmodal [data-customize-start]'); await T.idle();}
        x=document.querySelector('#rzmodal .rzm-x'); if(x)x.click();
      }finally{window.fetch=of; await T.resync(); document.querySelector('[data-tab="none"]').click();}
      return bad.join('；');
    """,
    'rest_buttons_case', {'fresh_page': True},
))
_STASH: dict = {}


def empty_board(board):
    """看板上一張職缺、一次表態都沒有(第一次用):先收起來,下一條放回去。"""
    import board_doc as bd
    def fn(p):
        _STASH.update(jobs=p['data']['jobs'], fb={k: p['fb'].pop(k) for k in list(p['fb']) if not k.startswith('__')})
        p['data']['jobs'] = []
    bd.rewrite(fn, board)
    return {}


def refill_board(board):
    import board_doc as bd
    def fn(p):
        p['data']['jobs'] = _STASH.pop('jobs')
        p['fb'].update(_STASH.pop('fb'))
    bd.rewrite(fn, board)
    return {}


APPLY_PRE.update(empty_board=empty_board, refill_board=refill_board)
APPLY_CHECKS.append((
    '每顆按鈕按一遍(其餘的):看板上還沒有職缺時,「🔎 打開找新職缺」打開找缺那一塊',
    r"""
      T.press('#tabs [data-tab="none"]'); await T.idle();     // 重新載入會回到上次停的那一頁:空看板的這顆在新職缺頁
      T.press('[data-openfind]'); await T.idle();
      var d=document.querySelector('#findrow details[data-fold="find"]');
      return d&&d.open?'':'按了打開找新職缺,找缺那一塊沒有展開';
    """,
    'empty_board', {'fresh_page': True},
))
APPLY_CHECKS.append(('每顆按鈕按一遍(其餘的):職缺放回看板', "return '';", 'refill_board', {'fresh_page': True, 'with_previous': True}))
PRE.update(APPLY_PRE)
CHECKS=CHECKS+APPLY_CHECKS
# 「每顆按鈕按一遍」補上已送出三種來源(agent 送出、外部送出、平台對帳,各有等回音和有結果的)和送出結果不明(頁在、頁不在)(#303):
# 示範看板的卡只有外部送出一種,上面那條按不到「沒送成」「其實送出了」「確認沒送出」「再投一次」
CHECKS.append((
    '流程按鍵:已送出三種來源、送出結果不明的每顆按鈕按一遍,每張卡只算在一個分頁、按了真的改、復原整張回到原樣',
    FLOW_INV + SENT_JS + r"""
      var I=P.ids, bad=[], clicks=0, F=window.__jobsalvoFlow, SEL='[data-undosent],[data-actsent],[data-applyclear],[data-back],[data-again],[data-adv]';
      stubConfirm(); ANSWER=true;
      try{
        for(const fid of I){
          var st0=(await T.state())[fid]||{}, tab=st0.app;
          var card=await openTab(tab,fid); if(!card){bad.push(tab+' 找不到 '+fid.slice(-12)); continue;}
          var sels=[].slice.call(card.querySelectorAll(SEL)).filter(function(x){return !x.disabled;}).map(function(x){
            var a=[].slice.call(x.attributes).filter(function(y){return /^data-/.test(y.name);})[0];
            return '['+a.name+'="'+a.value.replace(/"/g,'\\"')+'"]';});
          for(const sel of sels){
            var c2=await openTab(tab,fid), b=c2&&c2.querySelector(sel); if(!b||b.disabled)continue;
            var before=(await T.state())[fid], where=tab+' '+(st0.ds||'todo')+'/'+(st0.sent_by||'')+(st0.oc?'/'+st0.oc:'')+' '+sel.slice(0,20);
            b.click(); clicks++; await T.idle();
            inv().forEach(function(x){bad.push(where+':'+x);});
            var now=(await T.state())[fid];
            if(same(now,before))bad.push(where+':按了卡沒變');
            if(F.tabOf(fid)!==tab&&T.card(fid))bad.push(where+':卡已經到「'+F.tabOf(fid)+'」,卻還留在這一頁');
            var u=document.querySelector('#snack.on .snack-undo');
            if(!u){bad.push(where+':按了沒有復原'); continue;}
            u.click(); await T.idle();
            inv().forEach(function(x){bad.push(where+' 復原後:'+x);});
            var back=(await T.state())[fid]; if(!same(back,before))bad.push(where+':復原後沒回到原樣('+diff(before,back)+')');
          }
        }
      }finally{unstubConfirm();}
      await T.idle(); document.querySelector('[data-tab="none"]').click();
      if(clicks<9)bad.push('只按到 '+clicks+' 顆(八張卡應該有九顆)');
      return bad.slice(0,8).join('；');
    """,
    'sent_sources_case', {'fresh_page': True},
))



def drawn_case(board):
    """可以投了裡每一種投遞狀態各一張(還沒填、正在填、沒填成、停著等你、答案改過要重打、填了卡住、上傳的是舊檔、
    頁面不見了、你已確認、正在送出、送出結果不明):看板畫的要跟後台下一步的 view 一字不差。"""
    cards = [{'app': 'ship'}, _filled('running'), _filled('nopage', tab_id='', issues=['agent 的 Chrome 沒連上']),
             _filled(), _filled(), _filled('stuck', issues=['必填欄位沒填']),
             _filled('stale', stale='履歷換成「別的」'), _filled('gone', tab_id='', issues=['填好的那一頁不見了']),
             dict(_filled('confirmed'), approve={'at': '2026-01-01T00:07:00', 'snap': {}}), _filled('sending'),
             dict(_filled('unsure', submit_fail={'at': '2026-01-01T00:08:00', 'problems': ['沒看到成功頁面'], 'clicked': True}),
                  approve={'at': '2026-01-01T00:07:00', 'snap': {}})]

    def extra(fb, ids):
        bank = [e for e in fb.get('__ans__') or [] if e.get('k') != 'bc_drawn']
        bank.append({'k': 'bc_drawn', 'q': '畫法檢查用', 'v': 'Yes', 'zh': '是', 'at': '2026-01-01'})
        fb['__ans__'] = bank
        fb[ids[4]]['form']['f'] = [{'q': 'Drawn?', 'src': 'bank', 'k': 'bc_drawn', 'refill': 1}]
    return _seed(board, cards, extra)


PRE['drawn_case'] = drawn_case
CHECKS.append((
    '代投那一塊照後台的下一步畫:每一種投遞狀態,卡上那一行、按鈕(能不能按、為什麼不能)、擋住的原因、要你處理的、🚀 填表進度,'
    '跟 /api/next 的 view 一字不差(看板不自己判斷,#343)',
    r"""
      var I=P.ids, bad=[], n=0;
      await T.resync(); document.querySelector('[data-tab="ship"]').click(); await T.idle();
      [].slice.call(document.querySelectorAll('#app .cogrp')).forEach(function(d){if(!d.open)d.querySelector('summary').click();});
      await T.until(function(){return T.card(I[I.length-1]);},5000);
      // 自動流程會在背景替沒在跑的「正在填/正在送出」收尾(#625):畫面和下一步要出自同一版看板才能比
      var ver=function(){return fetch('/api/rev').then(function(r){return r.json();}).then(function(d){return d.rev;});}, v0, N, tries=0;
      do{ if(++tries>5)return '看板一直在改,拿不到同一版的畫面和下一步';
        v0=await ver(); await T.resync(); N=await fetch('/api/next').then(function(r){return r.json();});
      }while(await ver()!==v0);
      var todo=document.querySelector('#app .todo'), fl=document.getElementById('filllistbar');
      I.forEach(function(id,i){var c=T.card(id), v=(N[id]||{}).view, w='第 '+i+' 張';
        if(!c||!v){bad.push(w+(c?':下一步沒有這張':':畫面上沒有這張')); return;}
        var line=c.querySelector('.ap-line'); if(!line){bad.push(w+':沒畫代投那一塊'); return;} n++;
        var st=[].slice.call(line.querySelectorAll('.ap-st > span, .ap-st > b')).map(function(x){
          if(x.classList.contains('ap-sync-shots'))return '';
          var summary=x.querySelector('.ap-sync-detail summary');
          return (summary||x).textContent;});
        var want=v.line.map(function(x){return x[1];});
        if(st.join('|')!==want.join('|'))bad.push(w+' 那一行「'+st.join('|')+'」,下一步「'+want.join('|')+'」');
        var why=(line.querySelector('.ap-why')||{}).textContent||'';
        if(why!==(v.why||''))bad.push(w+' 擋住的原因「'+why+'」,下一步「'+v.why+'」');
        // 第一層只有一顆(下一步算的主按鈕,沒有就第一顆按得下去的),其他照順序在卡上的 ⋯(#807 第 5 點)
        var txt=function(b){return b.textContent+(b.disabled?' ⛔'+b.title:'');};
        var bs=[].slice.call(line.querySelectorAll('.ap-acts button')).map(txt);
        var wb=v.buttons.map(function(b){return b.label+(b.off?' ⛔'+b.off:'');});
        var pick=v.buttons.filter(function(b){return b.main;})[0]||v.buttons.filter(function(b){return !b.off;})[0];
        var top=pick?[pick.label+(pick.off?' ⛔'+pick.off:'')]:[];
        if(bs.join('|')!==top.join('|'))bad.push(w+' 第一層按鈕「'+bs.join('|')+'」,該是「'+top.join('|')+'」');
        var more=[].slice.call(c.querySelectorAll('.sr-r button')).map(txt), rest=wb.filter(function(b){return b!==top[0];}), at=0;
        rest.forEach(function(b){var k=more.indexOf(b,at); if(k<0)bad.push(w+' ⋯ 裡沒有「'+b+'」(或順序不對)'); else at=k+1;});
        var tr=todo&&todo.querySelector('[data-todogo="'+CSS.escape(id)+'"]'), tt=tr?tr.closest('li').querySelector('.todo-why').textContent:'';
        if(!v.busy&&v.todo&&tt.indexOf(v.todo)!==0)bad.push(w+' 要你處理的「'+tt+'」,下一步「'+v.todo+'」');
        if((!v.todo||v.busy)&&tr)bad.push(w+' 下一步沒有要你處理,卻列在要你處理的');
        var fr=fl&&fl.querySelector('[data-fillgo="'+CSS.escape(id)+'"]'), row=fr&&fr.closest('.fl-row');
        if(v.fill.kind==='todo'){if(row)bad.push(w+' 還沒填,🚀 卻列了一行');}
        else if(!row||row.className.indexOf('fl-'+v.fill.kind)<0)bad.push(w+' 🚀 沒放在「'+v.fill.kind+'」那一格');
        else if(v.fill.text&&row.querySelector('.fl-st').textContent!==v.fill.text)bad.push(w+' 🚀 寫「'+row.querySelector('.fl-st').textContent+'」,下一步「'+v.fill.text+'」');});
      if(n<I.length)bad.push('只比到 '+n+' 張');
      document.querySelector('[data-tab="none"]').click();
      return bad.slice(0,8).join('；');
    """,
    'drawn_case', {'fresh_page': True},
))




CHECKS.append((
    '按下去等後台回話:卡片在回話前維持原樣、按鈕全部停用,連按兩下只送一次;回話後照後台存好的畫,可以復原(#343、user story 5)',
    r"""
      var I=P.ids, bad=[], id=I[3], sent=[];
      await T.resync(); document.querySelector('[data-tab="ship"]').click(); await T.idle();
      [].slice.call(document.querySelectorAll('#app .cogrp')).forEach(function(d){if(!d.open)d.querySelector('summary').click();});
      await T.frame();   // 展開記在 toggle 事件裡(下一輪才到):人點完公司列再按按鈕,中間一定隔得到
      var c=await T.until(function(){return T.card(id);},5000); if(!c)return '找不到停著等你的那張';
      var b=c.querySelector('[data-approve]:not([disabled])'); if(!b)return '那張沒有能按的「✅ 確認送出」';
      var before=c.querySelector('.ap-line').textContent, f0=window.fetch;
      window.fetch=function(u,o){if(String(u).indexOf('/api/save')>=0&&/"ev":"confirm"/.test((o&&o.body)||''))sent.push(1); return f0.apply(this,arguments);};
      try{
        b.click(); b.click();
        var c1=T.card(id), line=c1&&c1.querySelector('.ap-line');
        if(!line||line.textContent!==before)bad.push('後台還沒回話,卡上那一行就變了('+before+' → '+(line?line.textContent:'沒有')+')');
        var live=c1?[].slice.call(c1.querySelectorAll('button')).filter(function(x){return !x.disabled;}):[];
        if(live.length)bad.push('等後台回話時還有 '+live.length+' 顆按得下去('+live[0].textContent.trim()+')');
        var again=c1&&c1.querySelector('[data-approve]'); if(again)again.click();
        await T.frame(); await T.idle();
      }finally{window.fetch=f0;}
      if(sent.length!==1)bad.push('確認送出送了 '+sent.length+' 次');
      var st=((await T.state())[id]||{}).ds;
      if(st!=='confirmed')bad.push('後台回話後不是你已確認('+st+')');
      var c2=T.card(id); if(!c2||!/你已確認/.test(c2.textContent))bad.push('後台回話後卡上沒照存好的畫(還沒寫你已確認:'+(c2?c2.querySelector('.ap-line').textContent:'沒有卡')+')');
      var u=document.querySelector('#snack.on .snack-undo');
      if(!u)bad.push('確認之後沒有復原'); else{u.click(); await T.frame(); await T.idle();
        if(((await T.state())[id]||{}).ds!=='parked')bad.push('復原後沒回到停著等你');}
      document.querySelector('[data-tab="none"]').click();
      return bad.join('；');
    """,
    'drawn_case', {'fresh_page': True},
))


# 量測檢查:路徑上的選擇器照目前介面寫,旁邊保留使用者看到的字。
A11Y_SCENES = [
    ('桌機首頁', 'home', ['wide', 'wide-dark']),
    ('桌機新職缺第一家公司卡片', 'newjob', ['wide', 'wide-dark']),
    ('桌機待你決定第一家公司卡片', 'ready', ['wide', 'wide-dark']),
    ('桌機設定頁', 'settings', ['wide', 'wide-dark']),
    ('手機首頁', 'home', ['mobile', 'mobile-dark']),
    ('手機待你決定第一家公司卡片', 'ready', ['mobile', 'mobile-dark']),
]
A11Y_JS = r"""
 var screen=__SCREEN__, scene=__SCENE__;
 async function tab(id){var b=document.querySelector('#tabs [data-tab="'+id+'"]'); if(!b)throw new Error('找不到分頁 '+id); b.click(); await T.idle();}
 async function firstCard(id){await tab(id); var h=document.querySelector('#app summary.cohead');
   if(!h)throw new Error('沒有第一家公司'); if(!h.parentNode.open)h.click(); await T.idle();
   var c=document.querySelector('#app article[data-fid]'); if(!c)throw new Error('展開後沒有第一張卡');
   c.scrollIntoView({block:'start'}); window.scrollBy(0,-140); await T.frame();}
 if(scene==='newjob')await firstCard('none');
 else if(scene==='ready')await firstCard('ready');
 else if(scene==='settings'){await tab('cfg'); window.scrollTo(0,0); await T.frame();}
 else {await tab('none'); window.scrollTo(0,0); await T.frame();}
 var theme=matchMedia('(prefers-color-scheme: dark)').matches?'深色':'淺色';
 var tags=['wcag2a','wcag2aa','wcag21a','wcag21aa','wcag22a','wcag22aa'];
 var result=await axe.run(document,{runOnly:{type:'tag',values:tags}});
 function short(s,n){s=String(s||'').replace(/\s+/g,' ').trim(); return s.length>n?s.slice(0,n)+'…':s;}
 return result.violations.map(function(v){
   var nodes=v.nodes.slice(0,2).map(function(n,i){return '節點'+(i+1)+' html='+short(n.html,180)+' failure='+short(n.failureSummary,220);}).join('；');
   return screen+'／'+theme+'：'+v.id+'（'+v.nodes.length+' 個節點）'+(nodes?'；'+nodes:'');
 }).join('\n');
"""
for _screen, _scene, _profiles in A11Y_SCENES:
    _body = A11Y_JS.replace('__SCREEN__', json.dumps(_screen, ensure_ascii=False)).replace('__SCENE__', json.dumps(_scene))
    CHECKS.append((f'無障礙 WCAG 2.2 AA:{_screen}', _body, 'measure_none',
                   {'viewports': _profiles, 'fresh_page': True}))

STEP_ROUTES = {
    'open': {'label': '首頁 → 一張一張看', 'steps': [], 'target': '[data-rvstart="1"]', 'target_click': False},
    'mood': {'label': '首頁 → 第一家公司 → 喜歡',
             'steps': [['#app .cohead', '第一家公司'], ['#app article[data-fid] [data-s="like"]', '喜歡']],
             'target': '', 'target_click': False},
    'ship': {'label': '首頁 → 待你決定 → 第一家公司 → 可以投了 → 讓 Agent 填這張',
             'steps': [['#tabs [data-tab="ready"]', '待你決定'], ['#app .cohead', '第一家公司'],
                       ['#app article[data-fid] [data-adv="ship"]', '可以投了'], ['#tabs [data-tab="ship"]', '可以投了']],
             'target': '#app article[data-fid="同一張卡"] [data-runone^="apply|"]', 'target_click': True},
    'inbox': {'label': '首頁 → Agent 回報 → 第一件「你要做的」 → 處理好了',
              'steps': [['#inboxbar details.inbox-d > summary', 'Agent 回報'],
                        ['#inboxbar [data-ib] .ib-do', '第一件你要做的事']],
              'target': '#inboxbar [data-ib] [data-inboxdone]', 'target_click': False},
    'resume': {'label': '首頁 → 設定 → 你的履歷 → 上傳或換一份',
               'steps': [['#tabs [data-tab="cfg"]', '設定'],
                         ['#app details[data-fold="cfg:resumes"] > summary', '你的履歷']],
               'target': '#app details[data-fold="cfg:resumes"]', 'target_click': False},
}
STEP_BUDGETS: dict[str, dict[str, dict]] = {
    'open': {'wide': {'clicks':0, 'scroll':0}, 'mobile': {'clicks':0, 'scroll':0}},
    # 手機首頁照 G 版在公司列上面放了「要你處理」大數字格和三條流程(#657),第一家公司的卡要往下捲一點才按得到喜歡
    # 卡上沒核對到的欄位各標「agent 說的・沒核對到」、沒核對到的門檻寫原文不縮成「3+ 年」徽章(ADR 0012、A-40);
    # 示範資料全是沒核對到的,卡變高,手機上喜歡和可以投了要多捲一段(CI 量到 23→114、344→449,#582)
    'mood': {'wide': {'clicks':2, 'scroll':0}, 'mobile': {'clicks':2, 'scroll':114}},
    'ship': {'wide': {'clicks':5, 'scroll':0}, 'mobile': {'clicks':5, 'scroll':449}},
    'inbox': {'wide': {'clicks':2, 'scroll':0}, 'mobile': {'clicks':2, 'scroll':0}},
    'resume': {'wide': {'clicks':2, 'scroll':0}, 'mobile': {'clicks':2, 'scroll':0}},
}
# 捲動上限是 CI(Linux)量到的數字,只在 Linux 算(#728)。字型不同版面高度就不同,Mac 量到的捲動只印出來;點擊次數各平台一樣,照算。
if not sys.platform.startswith('linux'):
    for _b in STEP_BUDGETS.values():
        for _v in _b.values(): _v['scroll']=None
STEP_JS = r"""
 var route=__ROUTES__[P.step], bad=[], clicks=0, scrollPx=0, movedFid='', taskRow=null;
 document.documentElement.style.scrollBehavior='auto'; document.body.style.scrollBehavior='auto';
 function topCover(){var h=0; [].forEach.call(document.querySelectorAll('body *'),function(e){
   var p=getComputedStyle(e).position, r=e.getBoundingClientRect();
   if((p==='fixed'||p==='sticky')&&r.top<=2&&r.bottom>0&&r.width>=innerWidth/2&&r.height>0)h=Math.max(h,r.bottom);}); return h;}   // 窄的(桌機左邊側欄)不算蓋住上面
 function todoRow(){return [].find.call(document.querySelectorAll('#inboxbar [data-ib]'),function(r){
   return r.querySelector('.ib-do')&&r.querySelector('[data-inboxdone]');})||null;}
 async function expose(el,label){
   if(!el){bad.push('找不到「'+label+'」');return false;}
   var p=el.parentElement, sc=null;
   while(p&&p!==document.body){var cs=getComputedStyle(p); if(/auto|scroll|overlay/.test(cs.overflowX)&&p.scrollWidth>p.clientWidth+1){sc=p;break;} p=p.parentElement;}
   if(sc){for(var x=0;x<3;x++){var cr=sc.getBoundingClientRect(), max=sc.scrollWidth-sc.clientWidth, sx=sc.scrollLeft;
     var left=cr.left+sc.clientLeft+(sx>2?60:0), right=cr.left+sc.clientLeft+sc.clientWidth-(max-sx>2?60:0), er=el.getBoundingClientRect();
     var dx=er.left<left?er.left-left:(er.right>right?er.right-right:0); if(!dx)break;
     // 量測頁暫停吸附,否則瀏覽器會把分頁拉回箭頭底下,無法量到完整可見的最短距離。
     sc.style.scrollBehavior='auto'; sc.style.scrollSnapType='none';
     sc.scrollLeft=Math.max(0,Math.min(max,sx+dx)); await T.frame(); scrollPx+=Math.round(Math.abs(sc.scrollLeft-sx));}}
   for(var n=0;n<3;n++){var r=el.getBoundingClientRect(), safe=topCover()+2;
     if(r.top<safe-1&&window.scrollY>1&&el.closest('#tabs')){var sy0=window.scrollY;window.scrollTo(0,0);await T.frame();scrollPx+=Math.round(Math.abs(window.scrollY-sy0));continue;}
     var low=r.bottom-innerHeight, high=r.top-safe, dy=low>high?0:(0<low?low:(0>high?high:0));
     if(!dy)break; var sy=window.scrollY; window.scrollBy(0,dy); await T.frame(); scrollPx+=Math.round(Math.abs(window.scrollY-sy));}
   var r=el.getBoundingClientRect(), safe=topCover()+1;
   if(sc){var cr=sc.getBoundingClientRect(), max=sc.scrollWidth-sc.clientWidth, edge=cr.left+sc.clientLeft;
     if(r.left<edge+(sc.scrollLeft>2?60:0)-1||r.right>edge+sc.clientWidth-(max-sc.scrollLeft>2?60:0)+1){bad.push('「'+label+'」仍被橫向導覽裁住');return false;}}
   if(r.top<safe-1||r.bottom>innerHeight+1||r.left<0||r.right>innerWidth+1){bad.push('「'+label+'」無法完整出現在畫面內 ('+[Math.round(r.left),Math.round(r.top),Math.round(r.right),Math.round(r.bottom)].join(',')+'，viewport '+innerWidth+'×'+innerHeight+'，safe '+Math.round(safe)+')');return false;}
   return true;
 }
 function resolve(sel){
   if(P.step==='ship'&&sel==='#app article[data-fid] [data-adv="ship"]'){
     var c=document.querySelector('#app article[data-fid]'); if(c){movedFid=c.getAttribute('data-fid'); return c.querySelector('[data-adv="ship"]');} return null;}
   if(P.step==='inbox'&&sel==='#inboxbar [data-ib] .ib-do'){
     taskRow=todoRow(); return taskRow&&taskRow.querySelector(':scope > summary');}
   if(P.step==='ship'&&sel===route.target&&movedFid){var card=document.querySelector('#app article[data-fid="'+CSS.escape(movedFid)+'"]'); return card&&card.querySelector('[data-runone^="apply|"]');}
   if(P.step==='inbox'&&sel===route.target)return taskRow&&taskRow.querySelector('[data-inboxdone]');
   if(P.step==='resume'&&sel===route.target){var up=document.querySelector('#app details[data-fold="cfg:resumes"] input[data-cfup]');return (up&&up.closest('label.cfg-b'))||document.querySelector('#app details[data-fold="cfg:resumes"] [data-cfresadd="1"]');}
   return document.querySelector(sel);
 }
 function isDisabled(el){return el.matches(':disabled')||el.hasAttribute('disabled')||el.getAttribute('aria-disabled')==='true';}
 async function clickStep(item){var el=resolve(item[0]); if(el&&isDisabled(el)){bad.push('路線步驟「'+item[1]+'」已停用');return false;} if(!await expose(el,item[1]))return false; el.click(); clicks++; await T.idle(); return true;}
 if(P.step==='inbox'&&!todoRow()&&P.demo){
   var state=await T.state(), box=(state.__inbox__||[]).filter(function(x){return x.id!=='boardcheck-step-path';});
   box.push({id:'boardcheck-step-path',at:'2026-10-30T00:00:00',from:'代投',msg:'量測用：待你確認資料',need:'確認申請資料',n:1,url:'https://example.com/login'});
   await T.put('__inbox__',box); await T.resync();
 }
 window.scrollTo(0,0); await T.frame();
 if(P.step==='inbox'&&!todoRow())bad.push('沒有「要你處理」的待處理項目');
 else {
   for(var i=0;i<route.steps.length;i++){if(!await clickStep(route.steps[i]))break;}
   if(!bad.length&&route.target){var target=resolve(route.target);
     if(target&&isDisabled(target))bad.push('路線終點「'+route.label.split(' → ').pop()+'」已停用');
     else if(await expose(target,route.target)){if(route.target_click)clicks++;}}
 }
 var budget=P.demo&&P.budget?P.budget:null;
 if(budget){if(clicks>budget.clicks)bad.push(route.label+'：點擊多 '+(clicks-budget.clicks)+' 次（'+clicks+'，main 上限 '+budget.clicks+'）');
   if(budget.scroll!=null&&scrollPx>budget.scroll)bad.push(route.label+'：捲動多 '+(scrollPx-budget.scroll)+' px（'+scrollPx+'，main 上限 '+budget.scroll+'）');}
 return JSON.stringify({_stepMeasure:{step:P.step,label:route.label,clicks:clicks,scroll:scrollPx,budget:budget},failures:bad});
"""
STEP_JS = STEP_JS.replace('__ROUTES__', json.dumps(STEP_ROUTES, ensure_ascii=False))
for _step in STEP_ROUTES:
    CHECKS.append((f'步數:{STEP_ROUTES[_step]["label"]}', STEP_JS, 'measure_none',
                   {'viewports': ['wide', 'mobile'], 'fresh_page': True, 'step': _step}))

FIRST_SCREEN_TARGETS = [
    ('none', '新職缺', ['[data-rvstart="1"]', '#app p.applyempty', '#app .emptytab'], '新職缺先開始一張一張看；沒有新缺時讀空畫面的下一步。'),
    ('like', '喜歡', ['[data-rvstart="1"]', '#app p.applyempty', '#app .emptytab'], '喜歡的職缺先逐張檢查；空白時讀下一步說明。'),
    ('meh', '普通', ['[data-rvstart="1"]', '#app p.applyempty', '#app .emptytab'], '普通的職缺先逐張檢查；空白時讀下一步說明。'),
    ('dislike', '不喜歡', ['[data-rvstart="1"]', '#app p.applyempty', '#app .emptytab'], '不喜歡的職缺先逐張檢查；空白時讀下一步說明。'),
    ('grow', '差一點', ['[data-rvstart="1"]', '#app p.applyempty', '#app .emptytab'], '差一點的職缺先逐張檢查；空白時讀下一步說明。'),
    ('all', '全部', ['[data-rvstart="1"]', '#app p.applyempty', '#app .emptytab'], '全部職缺先逐張檢查；空白時讀下一步說明。'),
    ('prep', '準備履歷中', ['#app [data-prep="1"]', '#app p.applyempty', '#app .emptytab'], '準備這一階的履歷；沒有卡時讀空畫面的下一步。'),
    ('ready', '待你決定', ['#app [data-readyall="1"]', '#app p.applyempty', '#app .emptytab'], '把驗收過的卡送到可以投了；空白時讀下一步說明。'),
    ('ship', '可以投了', ['#app [data-applyrun="fill"]', '#app p.applyempty', '#app .emptytab'], '讓 Agent 開始填表；空白時讀下一步說明。'),
    ('sent', '已投出', ['#app [data-replyrun="1"]', '#app p.applyempty', '#app .emptytab'], '查已投職缺的應徵進度；空白時讀下一步說明。'),
    ('iv', '面試準備', ['#app p.applyempty', '#app .emptytab', '#app .iv-jrow'], '依面試狀態讀下一步說明，或打開第一場面試。'),
    ('techerr', '出錯了', ['#app .emptytab', '#app .cohead'], '沒有錯誤卡時讀如何標記的說明；有錯誤卡時打開第一家公司。'),
    ('rm', '已移除', ['#app .rmback button[data-rmback]', '#app article[data-fid] [data-rm="0"]'], '有卡時用整批或卡上的放回按鈕；沒有卡時讀空頁說明。'),
    ('cfg', '設定', ['#app [data-cfgo="cfg:resumes"]', '#app details[data-fold="cfg:resumes"] > summary'], '未完成設定時先上傳履歷；已有履歷時展開「你的履歷」查看或更換檔案。'),
]
FIRST_SCREEN_JS = r"""
 var rows=__TARGETS__, bad=[];
 function visible(e){if(!e)return false;var s=getComputedStyle(e),r=e.getBoundingClientRect();return s.display!=='none'&&s.visibility!=='hidden'&&r.width>0&&r.height>0;}
 function isDisabled(e){return e.matches(':disabled')||e.hasAttribute('disabled')||e.getAttribute('aria-disabled')==='true';}
 function hitName(e){return e?e.tagName.toLowerCase()+(e.id?'#'+e.id:'')+(typeof e.className==='string'&&e.className.trim()?'.'+e.className.trim().replace(/\s+/g,'.'):''):'空白';}
 for(var i=0;i<rows.length;i++){
   var row=rows[i], tab=document.querySelector('#tabs [data-tab="'+row[0]+'"]');
   if(!tab){bad.push(row[1]+'：找不到分頁');continue;}
   tab.click(); await T.idle();
   if(row[0]==='cfg')await T.until(function(){return document.querySelector('#app [data-cfgo="cfg:resumes"]')||document.querySelector('#app details[data-fold="cfg:resumes"] > summary');},8000);
   window.scrollTo(0,0); await T.frame();
   var el=null, used='';
   if(row[0]==='rm'){
     var batch=document.querySelector(row[2][0]);
     if(visible(batch)&&!isDisabled(batch)){el=batch;used=row[2][0];}
     else{
       var co=document.querySelector('#app .cogrp .cohead');
       if(co&&!co.parentNode.open){co.click();await T.idle();await T.frame();}
       var back=document.querySelector(row[2][1]);
       if(visible(back)&&!isDisabled(back)){el=back;used=row[2][1];}
       else{
         var count=document.querySelector('#app .applyhd .n'), empty=document.querySelector('#app .applygrp > p.applyempty:last-child');
         if(count&&Number(count.textContent)===0&&visible(empty)){el=empty;used='#app .applygrp > p.applyempty:last-child';}
       }
     }
   }else for(var j=0;j<row[2].length;j++){var c=document.querySelector(row[2][j]);if(visible(c)&&!isDisabled(c)){el=c;used=row[2][j];break;}}
   if(!el){bad.push(row[1]+'：找不到主要下一步（'+row[3]+'）');continue;}
   var r=el.getBoundingClientRect(), full=r.top>=-1&&r.left>=-1&&r.bottom<=innerHeight+1&&r.right<=innerWidth+1;
   if(!full)bad.push(row[1]+'：主要下一步未完整在第一屏（'+used+'，y='+Math.round(r.top)+'..'+Math.round(r.bottom)+'）');
   var hit=document.elementFromPoint(r.left+r.width/2,r.top+r.height/2);
   if(hit!==el&&!el.contains(hit))bad.push(row[1]+'：主要下一步中心點被 '+hitName(hit)+' 蓋住（'+used+'）');
 }
 return bad.join('；');
"""
FIRST_SCREEN_JS = FIRST_SCREEN_JS.replace('__TARGETS__', json.dumps(FIRST_SCREEN_TARGETS, ensure_ascii=False))
CHECKS.append(('第一屏:14 個分頁的主要下一步都完整可見、中心點沒有被遮住', FIRST_SCREEN_JS, 'measure_none',
               {'viewports': ['wide', 'mobile'], 'fresh_page': True}))
PRE['measure_none'] = lambda _board: None

def long_facts_case(board):
    import board_doc as bd
    loc = 'Remote-first across North America, Europe, and Asia; candidates may work from any approved home office with quarterly travel.'
    salary = 'TWD 1,200,000–1,800,000 per year, plus annual performance bonus, equity, and a flexible benefits allowance.'
    co = 'Acme Cloud'
    def mutate(data, _fb):
        job = data['jobs'][0]
        job['sum']['loc'] = loc
        job['sum']['salary'] = salary
    bd.set_data(mutate, live=board)
    return {'co': co, 'loc': loc, 'salary': salary}

PRE['long_facts_case'] = long_facts_case

CHECKS.append((
    '卡片地點與薪資顯示全文、點擊展開', r"""
      var bad=[], tab=document.querySelector('#tabs [data-tab="all"]');
      if(!tab)return '找不到全部職缺分頁';
      tab.click(); await T.idle();
      var group=[].find.call(document.querySelectorAll('.cogrp'),function(g){
        var n=g.querySelector('.coname'); return n&&n.textContent.trim()===P.co;
      });
      if(!group)return '找不到測試公司「'+P.co+'」；目前公司列：'+[].map.call(document.querySelectorAll('.cogrp .coname'),function(n){return n.textContent.trim();}).slice(0,8).join('、');
      var summary=group.querySelector('summary'); if(summary&&!group.open)summary.click(); await T.idle();
      var card=[].find.call(group.querySelectorAll('.cards>.card'),function(c){
        return [].some.call(c.querySelectorAll('.facts .fact'),function(f){return f.textContent.indexOf(P.loc.slice(0,28))>=0;});
      });
      if(!card)return '測試職缺沒有出現在公司卡片列';
      var pairs=[['地點',P.loc],['薪資',P.salary]];
      for(var i=0;i<pairs.length;i++){
        var label=pairs[i][0], expected=pairs[i][1], prefix=expected.slice(0,28);
        var fact=[].find.call(card.querySelectorAll('.facts .fact'),function(x){return x.textContent.indexOf(prefix)>=0;});
        if(!fact){bad.push(label+'欄位沒有顯示');continue;}
        var text=fact.querySelector('.fact-t'), visible=(text||fact).textContent.trim();
        if(visible!==expected)bad.push(label+'只有 '+visible.length+'/'+expected.length+' 字');
        if(!text){bad.push(label+'沒有可展開文字');continue;}
        var line=parseFloat(getComputedStyle(text).lineHeight), before=text.getBoundingClientRect().height;
        if(!(line>0&&before>0&&before<=line*2+1))bad.push(label+'收合高度 '+Math.round(before)+'px，不是兩行內');
        text.click();
        if(!await T.until(function(){return text.classList.contains('open')&&text.getBoundingClientRect().height>before+Math.max(1,line*.5);},900))
          bad.push(label+'點擊後沒有量到全文展開');
      }
      return bad.join('；');
    """, 'long_facts_case', {'viewports':['mobile'], 'fresh_page':True}
))


CHECKS.append((
    '桌機搜尋時頁首寫明那個張數是搜尋結果,沒搜尋時不多寫', r"""
      document.querySelector('#tabs [data-tab="none"]').click(); await T.idle();
      var bad=[], q=document.getElementById('q'), t=function(){var e=document.querySelector('#pg-act .rvbar-t'); return e&&e.offsetParent?e.innerText.replace(/\s+/g,' ').trim():'';};
      if(/搜「/.test(t()))bad.push('沒搜尋就寫了搜尋');
      var co=document.querySelector('#app .coname').textContent.trim();
      T.type(q,co); await T.idle();
      var n=(document.querySelector('#pg-act .rv-n')||{}).textContent;
      if(t()!=='搜「'+co.toLowerCase()+'」 '+n+' 張等你表態')bad.push('搜尋時頁首寫的是「'+t()+'」');
      T.type(q,''); await T.idle();
      return bad.join('；');
    """, 'measure_none', {'viewports': ['wide'], 'fresh_page': True},
))


CHECKS.append((
    '手機上摘要每一欄的值用到整欄寬,來源小標籤不佔掉一截;沒核對到的每一欄照樣標', r"""
      document.querySelector('#tabs [data-tab="none"]').click(); await T.idle();
      var c=T.open(); if(!c)return '找不到卡片'; await T.idle();
      var bad=[], n=0; [].forEach.call(c.querySelectorAll('.sum .sr'),function(r){var v=r.querySelector('.srv:not(.nil)'), k=r.querySelector('.srk'); if(!v||!v.offsetParent)return; n++;
        var short=Math.round(r.getBoundingClientRect().right-v.getBoundingClientRect().right);
        if(short>2)bad.push(k.textContent+' 的值右邊空了 '+short+' px');
        if(!r.querySelector('.fact-unverified'))bad.push(k.textContent+' 沒標來源');});
      return n?bad.join('；'):'檢查前提不成立:卡上沒有摘要';
    """, 'measure_none', {'viewports': ['mobile', 'narrow'], 'fresh_page': True},
))


def stage_search_case(board):
    """流程四階和已移除各有兩家以上的卡(輪流放:隔壁幾張常是同一家)。"""
    five = [{'s': 'like', 'app': 'prep'}, {'s': 'like', 'app': 'ready'}, {'s': 'like', 'app': 'ship'}, _sent('manual'),
            {'s': 'like', 'rm': '2026-01-02'}]
    return _seed(board, five * 3)


PRE['stage_search_case'] = stage_search_case
CHECKS.append((
    '準備履歷、待你決定、可以投了、已投出、已移除也照搜尋字篩:結果在最上面、寫明搜到幾張共幾張,清掉就回來;從別處跳到沒搜到的卡照樣到得了', r"""
      var bad=[], q=document.getElementById('q');
      function cos(){return [].map.call(document.querySelectorAll('#app .coname'),function(n){return n.textContent.trim();});}
      async function tab(k){document.querySelector('#tabs [data-tab="'+k+'"]').click(); await T.idle();}
      for(var k of ['prep','ready','ship','sent','rm']){
        await tab(k); var all=cos(), one=all[0], n=all.filter(function(x){return x!==one;}).length;
        if(!all.length||!n){bad.push(k+' 檢查前提不成立:公司列是 '+all.join('、')); continue;}
        T.type(q,one); await T.idle();
        var got=cos(), head=document.querySelector('#app .applyhd');
        if(!got.length||got.some(function(x){return x!==one;}))bad.push(k+' 搜「'+one+'」列出 '+got.join('、'));
        if(!head||!/搜「.+」 \d+ 張 · 共 \d+/.test(head.textContent))bad.push(k+' 標題沒寫是搜尋結果:'+(head||{}).textContent);
        else if(document.querySelector('#app').getBoundingClientRect().top+80<head.getBoundingClientRect().top)bad.push(k+' 搜尋結果沒排在最上面');
        T.type(q,'沒有這個字'); await T.idle();
        if(cos().length||!/沒有含/.test(document.getElementById('app').textContent))bad.push(k+' 搜沒有的字,清單照樣列 '+cos().length+' 家');
        var clr=document.querySelector('#app [data-qclr]'); if(clr){clr.click(); await T.idle();} else{bad.push(k+' 沒有「清掉搜尋」'); T.type(q,''); await T.idle();}
        if(q.value||cos().length!==all.length)bad.push(k+' 清掉搜尋後清單沒回來('+cos().length+'/'+all.length+')');}
      await tab('ship'); var go=function(){return document.querySelector('#filllistbar [data-fillgo]');};
      if(go()){var to=go().getAttribute('data-fillgo'); T.type(q,'沒有這個字'); await T.idle(); go().click(); await T.idle();
        if(!T.card(to))bad.push('搜尋時從填表進度跳到卡,到不了那張');}
      T.type(q,''); await T.idle(); await tab('none');
      return bad.join('；');
    """, 'stage_search_case', {'fresh_page': True},
))


def company_search_case(board):
    """一張卡的公司名稱(中文名加英文名)不在卡名、摘要裡:只有公司欄有。"""
    co = '示範電子 Sample Electronics'
    def mutate(data, _fb):
        job = data['jobs'][0]
        job.update(target='**韌體工程師 · 示範電子**', title='韌體工程師', company=co, sum={'fit': '示範資料'})
    bd.set_data(mutate, live=board)
    return {'co': co}


PRE['company_search_case'] = company_search_case
CHECKS.append((
    '搜尋打完整公司名稱,那家公司的卡找得到', r"""
      document.querySelector('#tabs [data-tab="all"]').click(); await T.idle();
      var bad=[], q=document.getElementById('q'), names=function(){return [].map.call(document.querySelectorAll('#app .coname'),function(n){return n.textContent.trim();});};
      if(names().indexOf(P.co)<0)return '檢查前提不成立:公司列沒有「'+P.co+'」';
      T.type(q,P.co); await T.idle(); if(names().join()!==P.co)bad.push('打「'+P.co+'」,公司列是:'+(names().join('、')||'沒有'));
      T.type(q,''); await T.idle();
      return bad.join('；');
    """, 'company_search_case', {'fresh_page': True},
))


# 手機搜尋:按搜尋鈕打開獨立的一層(搜尋框、一行在哪一頁搜到幾張、結果),頁首那幾塊整個不畫;字刪光層仍開著,按返回鈕才關掉並回原頁。
SEARCH_VIEW_JS=r"""
      var ALWAYS=['#tabs','#pagehd','#hdr .tophd','#topbars'];
      var SV=ALWAYS.concat(['#waitbar','#findbar','#inboxbar','#filllistbar','#hdr .notes-wrap']);
      function shown(sel,doc){doc=doc||document; var e=doc.querySelector(sel); if(!e)return false; var r=e.getBoundingClientRect();
        return doc.defaultView.getComputedStyle(e).display!=='none'&&r.height>0&&r.width>0;}
      function stillShown(doc){return SV.filter(function(s){return shown(s,doc);});}
      function missing(doc){return ALWAYS.filter(function(s){return !shown(s,doc);});}
      function isOn(){return document.body.classList.contains('sv');}
      function lineText(){var e=document.getElementById('svtxt'); return e?e.textContent.trim():'';}
      function scrollInfo(){return Math.round(window.pageYOffset||0);}
      async function openSv(){T.press('#ftog'); await T.idle(); await T.frame();}
      async function typeQ(v){T.type(document.getElementById('q'),v); await T.idle(); await T.frame();}
      async function closeSv(){T.press('#hdr [data-svback]'); var ok=await T.until(function(){return !isOn();},4000); await T.frame(); return ok;}
      async function setup(){
        document.querySelector('#tabs [data-tab="none"]').click(); await T.idle();
        var co=document.querySelector('#app .coname'); if(!co)return {err:'新職缺頁沒有公司列,測不了搜尋'};
        return {word:co.textContent.trim().toLowerCase()};}
      // 示範看板很矮捲不動:墊一塊高度在 #app 外面。捲到搜尋鈕還按得到的位置(頁首不黏著,真的只點得到這一段),量得出捲動位置有沒有回去
      async function scrollToButton(){if(!document.getElementById('bc-spacer')){var d=document.createElement('div'); d.id='bc-spacer'; d.style.height='1600px'; document.body.appendChild(d);}
        var r=document.getElementById('ftog').getBoundingClientRect(); window.scrollTo(0,Math.max(0,Math.floor(r.top+scrollInfo()+r.height/2)-2)); await T.frame(); return scrollInfo();}   // 鈕還露出一半
      function dropSpacer(){var sp=document.getElementById('bc-spacer'); if(sp)sp.remove(); window.scrollTo(0,0);}
"""

CHECKS.append((
    '手機搜尋是獨立的搜尋結果畫面:按搜尋鈕打開,有字時只剩搜尋框、在哪一頁搜到幾張、結果;字刪光層仍開著(搜尋框、焦點都在),按返回關掉回原頁、捲動位置和焦點照搜尋前',
    SEARCH_VIEW_JS + r"""
      var bad=[], st=await setup(); if(st.err)return st.err;
      var y0=await scrollToButton(), href0=location.href;
      if(y0<10)return '檢查前提不成立:搜尋鈕捲不到離頁頂 10 px 以外('+y0+' px),量不出捲動位置有沒有回去';
      var m0=missing(); if(m0.length)bad.push('搜尋前這幾塊就不在畫面上:'+m0.join('、'));
      await openSv();
      if(!isOn())return '按了搜尋鈕沒有打開搜尋層';
      var left=stillShown(); if(left.length)bad.push('剛打開搜尋層這幾塊還畫著:'+left.join('、'));
      if(!shown('#hdr .searchbar'))bad.push('打開搜尋層搜尋框不見了');
      if(!shown('#hdr [data-svback]'))bad.push('打開搜尋層沒有返回鈕');
      if(document.activeElement!==document.getElementById('q'))bad.push('打開搜尋層焦點不在搜尋框');
      if(!/^在新職缺搜尋,共 \d+ 張/.test(lineText()))bad.push('還沒打字時那一行寫的不是「在新職缺搜尋,共 N 張」:'+lineText());
      if(scrollInfo()>2)bad.push('搜尋層沒有從最上面開始('+scrollInfo()+' px)');
      await typeQ(st.word);
      left=stillShown(); if(left.length)bad.push('搜尋有字時這幾塊還畫著:'+left.join('、'));
      var rows=[].slice.call(document.querySelectorAll('#app .cogrp'));
      rows.slice(0,30).forEach(function(d){if(!d.open)d.querySelector('summary').click();});   // 卡在公司列裡,打開才數得到
      await T.frame(); var n=document.querySelectorAll('#app article[data-fid]').length;
      var m=/^在新職缺搜「(.+)」(\d+) 張/.exec(lineText());
      if(!shown('#hdr .sv-hit')||!m)bad.push('結果上方沒有「在新職缺搜「字」N 張」那一行:'+lineText());
      else{
        if(m[1]!==st.word)bad.push('那一行寫的字不是「'+st.word+'」:'+lineText());
        if(rows.length<=30&&+m[2]!==n)bad.push('那一行寫 '+m[2]+' 張,結果卻有 '+n+' 張');}
      if(document.querySelector('#app [data-ctlfold]'))bad.push('結果上方還有「篩選 · 排序」');
      var first=document.querySelector('#app .cogrp');
      if(!first)bad.push('搜「'+st.word+'」沒有結果,測不了第一屏');
      else if(first.getBoundingClientRect().top>innerHeight/3)bad.push('第一筆結果在 '+Math.round(first.getBoundingClientRect().top)+' px,不在第一屏上方('+innerHeight+' 高)');
      // 字刪光:層仍開著,搜尋框、焦點還在,頁首不閃出來
      await typeQ('');
      if(!isOn())bad.push('字刪光之後搜尋層關掉了');
      left=stillShown(); if(left.length)bad.push('字刪光之後這幾塊閃出來了:'+left.join('、'));
      if(!shown('#hdr .searchbar')||!shown('#hdr [data-svback]'))bad.push('字刪光之後搜尋框或返回鈕不見了');
      if(document.activeElement!==document.getElementById('q'))bad.push('字刪光之後焦點離開了搜尋框');
      // 再打字、按返回:回原頁,捲動位置和焦點照搜尋前
      await typeQ(st.word);
      if(!await closeSv())bad.push('按了返回,搜尋層沒關');
      m0=missing(); if(m0.length)bad.push('按返回後這幾塊沒回來:'+m0.join('、'));
      if(shown('#hdr [data-svback]')||shown('#hdr .searchbar'))bad.push('按返回後搜尋框或返回鈕還在');
      if(document.getElementById('q').value)bad.push('按返回後搜尋框還有字');
      if(Math.abs(scrollInfo()-y0)>2)bad.push('按返回後捲動位置是 '+scrollInfo()+' px,搜尋前是 '+y0+' px');
      if(document.activeElement!==document.getElementById('ftog'))bad.push('按返回後焦點沒有回到搜尋鈕');
      if(location.href!==href0)bad.push('按返回後網址變了:'+location.href);
      dropSpacer();
      return bad.join('；');
    """,
    'no_setup', {'viewports': ['mobile'], 'fresh_page': True},
))

CHECKS.append((
    '手機在階段頁(準備履歷)打開搜尋框打了字,再切回新職缺:直接是搜尋層(只剩搜尋框、在哪一頁搜到幾張、結果),不是攤著要你處理那幾塊的原頁',
    SEARCH_VIEW_JS + r'''
      var bad=[], st=await setup(); if(st.err)return st.err;
      document.querySelector('#tabs [data-tab="prep"]').click(); await T.idle(); await T.frame();
      await openSv();
      if(isOn())return '檢查前提不成立:階段頁不該有搜尋層';
      await typeQ(st.word);
      if(isOn())bad.push('階段頁打字就開了搜尋層');
      document.querySelector('#tabs [data-tab="none"]').click(); await T.idle(); await T.frame();
      if(!isOn())bad.push('從階段頁切回新職缺,搜尋框有字卻不是搜尋層');
      var left=stillShown(); if(left.length)bad.push('切回新職缺後這幾塊還畫著:'+left.join('、'));
      if(!/^在新職缺搜「.+」\d+ 張/.test(lineText()))bad.push('切回新職缺後沒有「在新職缺搜「字」N 張」那一行:'+lineText());
      if(isOn())await closeSv();
      return bad.join('；');
    ''',
    'no_setup', {'viewports': ['mobile'], 'fresh_page': True},
))

CHECKS.append((
    '手機帶著上次的搜尋字重新載入:看板照常畫出來、直接在搜尋層(只剩搜尋框、在哪一頁搜到幾張、結果)',
    SEARCH_VIEW_JS + r'''
      var bad=[], st=await setup(); if(st.err)return st.err;
      var key='sts_view', old=localStorage.getItem(key), rawSet=Storage.prototype.setItem;
      // 這一頁自己的防抖存檔(切分頁後 0.4 秒)會把剛寫的搜尋字蓋掉:這一頁寫 sts_view 的一律擋掉,只留這裡寫的
      Storage.prototype.setItem=function(k,v){if(k===key)return; return rawSet.apply(this,arguments);};
      rawSet.call(localStorage,key,JSON.stringify({a:'none',c:'all',f:'',q:st.word,y:0}));
      // 在同一個網址再載入一份(跟重新整理一樣從 localStorage 讀回搜尋字),窗口寬 390 所以是手機版面
      var fr=document.createElement('iframe'); fr.style.cssText='position:fixed;left:0;top:0;width:390px;height:800px;border:0;z-index:99999;background:#fff';
      fr.src=location.href; document.body.appendChild(fr);
      try{
        await new Promise(function(r){fr.addEventListener('load',r,{once:true});});
        var d=fr.contentDocument;
        if(!await T.until(function(){return d.querySelector('#app .cogrp');},8000))return '帶著搜尋字重新載入後看板沒畫出來(程式在載入途中丟錯)';
        if(!d.body.classList.contains('sv'))return '帶著搜尋字重新載入後沒有直接在搜尋層';
        var left=stillShown(d); if(left.length)bad.push('重新載入後這幾塊還畫著:'+left.join('、'));
        if(!shown('#hdr .searchbar',d)||!shown('#hdr [data-svback]',d))bad.push('重新載入後搜尋框或返回鈕不見了');
        if(d.getElementById('q').value!==st.word)bad.push('重新載入後搜尋框裡的字不是「'+st.word+'」');
        var tx=(d.getElementById('svtxt')||{}).textContent||'';
        if(!/^在新職缺搜「.+」\d+ 張/.test(tx.trim()))bad.push('重新載入後沒有「在新職缺搜「字」N 張」那一行:'+tx);
      }finally{
        Storage.prototype.setItem=rawSet; fr.remove(); if(old===null)localStorage.removeItem(key); else rawSet.call(localStorage,key,old);}
      return bad.join('；');
    ''',
    'no_setup', {'viewports': ['mobile'], 'fresh_page': True},
))

CHECKS.append((
    '重新載入時,存下來的分頁、類別、標籤已經不存在(舊版的名稱):看板照沒存過的情況開場(新職缺亮著、有卡片),分頁組記的舊分頁也不卡住',
    SEARCH_VIEW_JS + r'''
      var bad=[], st=await setup(); if(st.err)return st.err;
      var K='sts_view', LK='jobsalvo.lasttab', oldV=localStorage.getItem(K), oldL=localStorage.getItem(LK);
      async function load(view){
        localStorage.setItem(K,JSON.stringify(view)); localStorage.setItem(LK,JSON.stringify({find:'go',flow:'zzz',misc:'old'}));
        var fr=document.createElement('iframe'); fr.style.cssText='position:fixed;left:0;top:0;width:390px;height:800px;border:0;z-index:99999;background:#fff';
        fr.src=location.href; document.body.appendChild(fr);
        await new Promise(function(r){fr.addEventListener('load',r,{once:true});});
        await T.until(function(){return fr.contentDocument.querySelector('#tabs .tab');},8000);
        return fr;}
      try{
        var cases=[['分頁叫 go',{a:'go',c:'all',f:'',q:'',y:0}],['類別叫「已改名的類別」',{a:'none',c:'已改名的類別',f:'',q:'',y:0}],['標籤叫「已刪掉的標籤」',{a:'none',c:'all',f:'已刪掉的標籤',q:'',y:0}]];
        for(var i=0;i<cases.length;i++){
          var fr=await load(cases[i][1]), d=fr.contentDocument;
          try{
            var on=[].map.call(d.querySelectorAll('#tabs .tab.on'),function(t){return t.getAttribute('data-tab');});
            if(on.join()!=='none')bad.push('存的'+cases[i][0]+',重新載入後亮著的分頁是「'+on.join()+'」,不是新職缺');
            if(!d.querySelector('#app .cogrp'))bad.push('存的'+cases[i][0]+',重新載入後沒有任何卡片(空白頁)');
            if(d.querySelector('#facetf .ff'))bad.push('存的'+cases[i][0]+',重新載入後還掛著標籤篩選');
          }finally{fr.remove();}}
        var fr2=await load({a:'none',c:'all',f:'',q:'',y:0}), d2=fr2.contentDocument;
        try{
          var g=d2.querySelector('#tabs [data-botgrp="find"]'); if(g)g.click(); await T.idle();
          var on2=d2.querySelectorAll('#tabs .tab.on').length;
          if(on2!==1)bad.push('分頁組記的是舊分頁,按下分頁組後亮著的分頁有 '+on2+' 個');
        }finally{fr2.remove();}
      }finally{
        if(oldV===null)localStorage.removeItem(K); else localStorage.setItem(K,oldV);
        if(oldL===null)localStorage.removeItem(LK); else localStorage.setItem(LK,oldL);}
      return bad.join('；');
    ''',
    'no_setup', {'viewports': ['mobile'], 'fresh_page': True},
))

CHECKS.append((
    '手機搜尋層那一行寫出在哪一頁搜、還在生效的篩選條件,按「清掉條件」張數跟著變(搜尋的字留著);0 張時講得出為什麼是 0',
    SEARCH_VIEW_JS + r"""
      var bad=[], st=await setup(); if(st.err)return st.err;
      async function pickRange(v){T.press('#app [data-ctl="range"]'); await T.frame();
        var o=document.querySelector('#ctlmenu .ctlopt[data-val="'+v+'"]'); if(!o)return null;
        var lbl=o.querySelector('span').textContent.trim(); o.click(); await T.idle(); await T.frame(); return lbl;}
      function count(){var m=/搜「.*」(\d+) 張/.exec(lineText()); return m?+m[1]:-1;}
      try{
        await openSv(); await typeQ(st.word); var n0=count();
        if(n0<1)return '搜「'+st.word+'」沒有結果,測不了:'+lineText();
        if(/ · /.test(lineText()))bad.push('沒設條件那一行不該有條件:'+lineText());
        if(shown('[data-svclr]'))bad.push('沒設條件卻有「清掉條件」');
        await closeSv();
        // 挑一個會讓張數變的進板範圍(搜尋層看不到篩選列,先在原頁設好)
        var lbl=null, n1=-1, pickV=null, cand=['1','3','7','-3'];
        for(var i=0;i<cand.length;i++){
          lbl=await pickRange(cand[i]); if(lbl===null)continue;
          await openSv(); await typeQ(st.word); n1=count();
          if(n1!==n0){pickV=cand[i];break;}
          await closeSv();}
        if(n1===n0||n1<0)return '示範看板上找不到會讓「'+st.word+'」張數變的進板範圍,測不了條件那一行';
        var t=lineText();
        if(t.indexOf(' · 進板 '+lbl)<0)bad.push('那一行沒有寫出「進板 '+lbl+'」:'+t);
        if(t.indexOf('在新職缺搜「'+st.word+'」')!==0)bad.push('那一行沒有寫出在哪一頁搜什麼:'+t);
        if(!shown('[data-svclr]'))bad.push('有條件卻沒有「清掉條件」');
        else{
          T.press('[data-svclr]'); await T.idle(); await T.frame();
          if(count()!==n0)bad.push('按了清掉條件,張數是 '+count()+',該回到 '+n0);
          if(/ · /.test(lineText()))bad.push('按了清掉條件,那一行還寫著條件:'+lineText());
          if(shown('[data-svclr]'))bad.push('按了清掉條件,那顆鈕還在');
          if(document.getElementById('q').value!==st.word)bad.push('按了清掉條件,搜尋框裡的字也被清了');
          if(!isOn())bad.push('按了清掉條件,搜尋層關掉了');
          if(document.activeElement!==document.getElementById('q'))bad.push('按了清掉條件,焦點沒回搜尋框');}
        // 0 張:條件加搜尋字,講得出是哪一頁、搜的什麼字、哪個條件
        await closeSv(); lbl=await pickRange(pickV);
        await openSv(); await typeQ('zz-不會有的字');
        t=lineText(); var et=((document.querySelector('#app .emptytab')||{}).textContent||'');
        if(count()!==0)bad.push('搜不存在的字不是 0 張:'+t);
        if(t.indexOf('進板')<0)bad.push('0 張那一行沒寫條件:'+t);
        if(et.indexOf('新職缺')<0||et.indexOf('zz-不會有的字')<0||et.indexOf('進板')<0)bad.push('0 張的說明沒講是哪一頁、什麼字、什麼條件:'+et.trim());
        if(shown('#app [data-clearall]'))bad.push('搜尋層裡不該再有第二顆「清掉這些條件」');
        T.press('[data-svclr]'); await T.idle(); await T.frame();
        et=((document.querySelector('#app .emptytab')||{}).textContent||'');
        if(et.indexOf('進板')>=0||/ · /.test(lineText()))bad.push('清掉條件後 0 張的說明還寫著條件:'+lineText()+' / '+et.trim());
        await closeSv();
      }finally{
        if(isOn())await closeSv();
        var cl=document.querySelector('#app [data-clearall]'); if(cl){cl.click(); await T.idle();}   // 進板範圍記在 localStorage,還原
        localStorage.setItem('sts_range','0');}
      return bad.join('；');
    """,
    'no_setup', {'viewports': ['mobile'], 'fresh_page': True},
))

CHECKS.append((
    '手機搜尋時找新職缺正在跑或暫停:搜尋層一樣只剩搜尋框、在哪一頁搜到幾張、結果;關掉後找缺進度回來',
    SEARCH_VIEW_JS + r"""
      var bad=[], of=window.fetch, st=await setup(); if(st.err)return st.err;
      var fake=null;
      window.fetch=function(u){if(/\/api\/rev/.test(String(u)))return of.apply(this,arguments).then(function(r){return r.json();}).then(function(v){
          if(fake)v.research=fake; return new Response(JSON.stringify(v),{status:200,headers:{'Content-Type':'application/json'}});});
        return of.apply(this,arguments);};
      try{
        var kinds=[['正在跑',{phase:'run',running:true,mode:'wide',t0:Date.now()/1000,n:3,done:0}],
                   ['暫停中',{phase:'run',running:true,paused:true,mode:'wide',t0:Date.now()/1000,n:3,done:0}]];
        for(var i=0;i<kinds.length;i++){
          fake=kinds[i][1]; await T.resync();
          var fst=(document.getElementById('find-st')||{}).textContent||'';
          if(!/正在找|暫停中/.test(fst)||(i===1&&!/暫停中/.test(fst))){bad.push(kinds[i][0]+':假的找缺進度沒有畫出來,測不了:'+fst.trim().slice(0,40));continue;}
          await openSv(); await typeQ(st.word);
          var left=stillShown(); if(left.length)bad.push(kinds[i][0]+':搜尋有字時這幾塊還畫著:'+left.join('、'));
          if(document.querySelector('#findrow')&&shown('#findrow'))bad.push(kinds[i][0]+':找缺那一列還在畫面上');
          var first=document.querySelector('#app .cogrp');
          if(!first)bad.push(kinds[i][0]+':搜「'+st.word+'」沒有結果');
          else if(first.getBoundingClientRect().top>innerHeight/3)bad.push(kinds[i][0]+':第一筆結果在 '+Math.round(first.getBoundingClientRect().top)+' px,不在第一屏上方');
          if(!/^在新職缺搜「.+」\d+ 張/.test(lineText()))bad.push(kinds[i][0]+':沒有「在新職缺搜「字」N 張」那一行:'+lineText());
          if(!await closeSv())bad.push(kinds[i][0]+':按了返回搜尋層沒關');
          if(!shown('#findbar')||!shown('#findrow'))bad.push(kinds[i][0]+':關掉搜尋後找缺那一列沒回來');
          if(!shown('#pagehd'))bad.push(kinds[i][0]+':關掉搜尋後頁首沒回來');
        }
      }finally{window.fetch=of; fake=null;}
      await T.resync();
      return bad.join('；');
    """,
    'no_setup', {'viewports': ['mobile'], 'fresh_page': True},
))



def chains(todo):
    """把「接著上一條」的檢查(opts 的 with_previous)跟上一條綁成一串;分組時一串整個放同一組、照順序跑。"""
    out=[]
    for item in todo:
        if out and len(item)>3 and item[3].get('with_previous'):
            out[-1].append(item)
        else:
            out.append([item])
    return out


def checks_for_run(only='', fast=False):
    todo=[x for x in CHECKS if only in x[0]] if only else CHECKS
    if fast and not only:
        todo=[x for x in todo if not any(x[0].startswith(p) for p in SLOW)]
    return todo


CHECKS += [
 ('版本列保留上次成功更新並顯示最近失敗', r"""
   await T.idle();
   var original=window.fetch;
   window.fetch=function(url,options){
     if(String(url).split('?')[0]==='/api/update')return Promise.resolve({json:function(){return Promise.resolve({
       current:'current',latest:'current',new:false,blocked:'',auto:true,launchd:true,
       auto_status:{at:1700000000,version:'last-good',msg:'更新到 last-good 了',
         failure:{at:1700000100,msg:'新版套件安裝失敗'}}});}});
     return original.apply(this,arguments);};
   document.querySelector('[data-tab="cfg"]').click(); await T.idle(); window.fetch=original;
   var row=document.querySelector('#cfg-update');
   if(!row)return '設定頁沒有版本列';
   var text=row.textContent;
   return text.indexOf('last-good')>=0&&text.indexOf('新版套件安裝失敗')>=0?'':'版本列沒有同時保留上次成功版本和失敗原因:'+text;
 """, 'no_setup', {'viewports':['wide']}),
 ('開工沒收時顯示伺服器回覆的原因,真的在跑才說「正在跑」', r"""
   document.querySelector('[data-tab="prep"]').click(); await T.idle();
   var original=window.fetch, bad=[], cases=[
     [409,{msg:'正在更新，等更新結束再開始工作'},/^正在更新/],
     [409,{msg:'來源檔更新失敗:讀不到履歷原檔'},/^來源檔更新失敗:讀不到履歷原檔/],
     [423,{ok:false,err:'tampered',msg:'看板檔被別的程式改過'},/^看板檔被別的程式改過/],
     [409,{running:true,phase:'start',msg:'第 2 張'},/^正在跑/]];
   for(const [status,body,want] of cases){
     var button=await T.until(function(){return document.querySelector('[data-prep]:not([disabled])');},10000);
     if(!button){bad.push('找不到可按的準備履歷按鈕'); break;}
     window.fetch=function(url){
       if(String(url)==='/api/run/prep')return Promise.resolve({status:status,json:function(){return Promise.resolve(body);}});
       return original.apply(this,arguments);};
     button.click(); await T.idle(); window.fetch=original;
     if(!want.test(T.snack()))bad.push(status+'「'+body.msg+'」畫面說「'+T.snack()+'」');}
   return bad.join('；');
 """, 'no_setup', {'viewports':['wide']}),
 ('伺服器換版時輸入期間延後、輸入結束後重新整理', r"""
   await T.idle();
   var input=document.createElement('input'); input.id='server-version-unsaved-check';
   document.body.appendChild(input);
   var probe=T.changedServerVersion();
   input.focus(); input.value='還沒存的字'; input.dispatchEvent(new Event('input',{bubbles:true}));
   await T.resync();
   if(!probe.calls){probe.restore(); return '沒有詢問伺服器版本';}
   if(document.activeElement!==input)return '伺服器版本變了時輸入欄失去焦點';
   sessionStorage.setItem('jobsalvo-800-input-safe','yes');
   input.remove();
   document.dispatchEvent(new Event('focusout'));
   await T.resync(); probe.restore();
   return '輸入結束後沒有重新整理:'+JSON.stringify({calls:probe.calls,active:document.activeElement&&document.activeElement.tagName});
 """, 'no_setup', {'expected_reload':True,'expected_reload_marker':'jobsalvo-800-input-safe','viewports':['wide']}),
 ('設定有未存改動時延後、改回原值後重新整理', r"""
   document.querySelector('[data-tab="cfg"]').click();
   var box=await T.until(function(){return document.querySelector('[data-cfb="updates.auto"]');},10000);
   if(!box)return '設定頁沒有自動更新開關';
   window.__autoUpdateBefore=box.checked;
   box.checked=!box.checked; box.dispatchEvent(new Event('change',{bubbles:true}));
   var probe=T.changedServerVersion(); await T.resync();
   if(!probe.calls){probe.restore(); return '沒有詢問伺服器版本';}
   box=document.querySelector('[data-cfb="updates.auto"]');
   if(!box)return '設定未存時頁面已經重新整理';
   if(box.checked===window.__autoUpdateBefore)return '設定變更沒有留在未存工作副本';
   sessionStorage.setItem('jobsalvo-800-settings-safe','yes');
   box.checked=window.__autoUpdateBefore; box.dispatchEvent(new Event('change',{bubbles:true}));
   await T.resync(); probe.restore();
   return '設定改回原值後沒有重新整理';
 """, 'no_setup', {'fresh_page':True,'expected_reload':True,
                     'expected_reload_marker':'jobsalvo-800-settings-safe','viewports':['wide']}),
]


def unsaved_typing_case(board):
    """兩張卡:一張填好停著等他(可以叫 agent 改),一張有等他看的客製版(可以寫意見退回)。"""
    out = _seed(board, [_filled(), {'app': 'ready', 'resume_id': CHECK_RESUME, 'lang': 'zh', 'custom_docs': {
        'resume:' + CHECK_RESUME + ':zh': {'status': 'review', 'name': '看板檢查履歷'}}}])
    return {'fix': out['ids'][0], 'review': out['ids'][1]}


PRE['unsaved_typing_case'] = unsaved_typing_case
# 打了字、按鈕還沒按就離開輸入框,這時剛好換版:字要留著;清掉或關掉視窗之後才重新整理
for _where, _open, _field, _done in (
        ('面試題的編輯視窗', "document.querySelector('[data-tab=\"iv\"]').click(); await T.idle(); T.press('#app [data-ivview=\"bank\"]'); T.press('[data-ivnew]'); await T.idle();",
         '#rzmodal #ive-script', "T.press('#rzmodal .rzm-x');"),
        ('叫 agent 改的那一格', "await openShip(P.fix); T.press('[data-applyfixopen]',T.card(P.fix)); await cardOf(P.fix);",
         '[data-applynote]', "T.type(box(),'');"),
        ('退回客製版的意見', "await T.resync(); document.querySelector('[data-tab=\"ready\"]').click(); await T.idle(); await cardOf(P.review);",
         '[data-cust-feedback]', "T.type(box(),'');"),
        ('貼職缺網址那一格', "await T.idle();", '#add-urls', "T.type(box(),'');")):
    CHECKS.append((f'換版時不弄丟還沒存的字:{_where}', OPEN_SHIP + f"""
      var box=function(){{return document.querySelector({json.dumps(_field)});}};
      {_open}
      if(!box())return '找不到那一格';
      box().focus(); T.type(box(),'還沒存的字'); box().blur(); T.leave(box());
      var probe=T.changedServerVersion(); await T.resync(); await T.frame();
      if(!probe.calls){{probe.restore(); return '沒有詢問伺服器版本';}}
      if(!await T.stays(function(){{return box()&&box().value==='還沒存的字';}},1000)){{probe.restore(); return '打的字不見了';}}
      sessionStorage.setItem({json.dumps('unsaved-typing-' + _field)},'yes');
      {_done} await T.resync(); probe.restore();
      return '沒有還沒存的字了,卻沒有重新整理到新版';
    """, 'unsaved_typing_case', {'fresh_page': True, 'expected_reload': True,
                                 'expected_reload_marker': 'unsaved-typing-' + _field, 'viewports': ['wide']}))


def refilled_case(board):
    return {'id': _seed(board, [_filled()])['ids'][0]}


PRE['refilled_case'] = refilled_case
CHECKS.append((
    '確認送出:畫面還停在上一輪、表單其實重填過,不收,請他重新看過;再按一次才確認', OPEN_SHIP + r"""
      var bad=[], card=await openShip(P.id); if(!card)return '可以投了找不到那張卡';
      var of=window.fetch;   // 這段時間輪詢連不上:這一頁還不知道別處重填過
      window.fetch=function(u){return String(u).indexOf('/api/rev')===0?Promise.reject(new Error('檢查用:輪詢連不上')):of.apply(this,arguments);};
      try{
        var no=await T.ds(P.id,[['page_lost',{issues:['x']}],['fill_start',{apply:{stage:'fill',at:'2026-01-02T00:00:00',issues:[]}}],
          ['fill_ok',{apply:{stage:'fill',at:'2026-01-02T00:00:00',issues:[],session:'bc-s',tab_id:'5',delivery:{method:'direct_upload'}}}]]);
        if(no.length)return '重填沒湊出來:'+JSON.stringify(no);
        T.press('[data-approve]',await cardOf(P.id)); await T.idle();
        if(((await T.state())[P.id]||{}).ds!=='parked')bad.push('沒看過的那一輪被確認送出了');
        if(!/重新填過/.test(T.snack()))bad.push('沒說為什麼不收(「'+T.snack()+'」)');
      }finally{window.fetch=of;}
      if(bad.length)return bad.join('；');
      await T.resync(); T.press('[data-approve]',await cardOf(P.id)); await T.idle();
      if(((await T.state())[P.id]||{}).ds!=='confirmed')bad.push('看到新的一輪之後按確認送出,沒有收');
      T.press('[data-unapprove]',await cardOf(P.id)); await T.idle();
      return bad.join('；');
    """, 'refilled_case', {'fresh_page': True, 'viewports': ['wide']}))

CHECKS.append((
    '手機上四顆表態按鈕(不喜歡／普通／差一點／喜歡)的字各在自己的按鈕裡、不疊到旁邊,高度至少 44px', r"""
      var bad=[]; T.open(0); await T.frame();
      function look(root,where){[...root.querySelectorAll('.fb-b')].forEach(function(b){
        var r=document.createRange(); r.selectNodeContents(b); var t=r.getBoundingClientRect(), q=b.getBoundingClientRect(), n=where+'「'+b.textContent.trim()+'」';
        if(t.left<q.left-.5||t.right>q.right+.5||t.top<q.top-.5||t.bottom>q.bottom+.5)bad.push(n+'的字超出按鈕');
        if(q.height<44)bad.push(n+'只有 '+q.height+'px 高');});}
      var row=document.querySelector('#app .fb-btns'); if(!row)return '卡上沒有表態按鈕'; look(row,'卡片');
      document.querySelector('[data-rvstart]').click(); await T.frame();
      var rv=document.querySelector('.rv-card .fb-btns'); if(!rv)bad.push('一張一張看沒有表態按鈕'); else look(rv,'一張一張看');
      document.dispatchEvent(new KeyboardEvent('keydown',{key:'Escape',bubbles:true})); await T.frame();
      return bad.join('；');
    """, 'no_setup', {'fresh_page': True, 'viewports': ['mobile', 'narrow']}))


def clean_sandbox(page, board, home):
    """開一份看板副本,網址要是這個瀏覽器沒存過東西的。
    ego 的瀏覽器資料跨次留著,也不准清(tests/test_ego_door.py);macOS 的埠照順序發,繞一圈會撞回
    以前某一輪用過的埠,看板開場就帶著那一輪記住的分頁、篩選(#769:一開場停在「可以投了」)。撞到就換一個埠。"""
    for _ in range(20):
        sb=shot.Sandbox(board, home=home)
        page.goto(sb.url+'/api/rev')   # 只回版本號的小包:看板程式沒跑,不會先寫東西進去
        if not page.run('localStorage.length'): return sb
        sb.close()
    sys.exit('連換 20 個埠,瀏覽器在每一個都存過東西')


def run_shards(n):
    """分成 n 組同時跑(跟 Playwright 的 --shard、pytest-xdist 一樣的做法):每組一個行程,各自開看板副本和瀏覽器。
    回結束碼:任一組失敗就是 1。"""
    logs=[tempfile.TemporaryFile(mode='w+',encoding='utf-8') for _ in range(n)]   # 各寫各的,不會互相卡住
    procs=[subprocess.Popen([sys.executable,os.path.abspath(__file__),*sys.argv[1:],'--shard',f'{k}/{n}'],   # 有 --shard 的不再分組
                            stdout=logs[k],stderr=subprocess.STDOUT) for k in range(n)]
    code=0
    for k,p in enumerate(procs):
        p.wait(); logs[k].seek(0); out=logs[k].read(); logs[k].close()
        if out.strip(): print(f'── 第 {k+1}/{n} 組 ──\n'+out.rstrip())
        code=code or (1 if p.returncode else 0)
    return code


def main():
    ap=argparse.ArgumentParser()
    ap.add_argument('--board',default='',help='拿哪一份看板的資料來測(只讀它的資料;外殼一律用 board/ 的)。預設是示範看板(demo.py)')
    ap.add_argument('--quiet',action='store_true')
    ap.add_argument('--only',default='',help='只跑名稱含這段字的檢查(除錯用:檢查之間會互相影響,單跑才分得出來)')
    ap.add_argument('--timing',action='store_true',help='最後列出每一條花幾秒(找慢的那幾條)')
    ap.add_argument('--workers',type=int,default=int(os.environ.get('BOARD_CHECK_WORKERS') or 1),
                    help='分成幾組同時跑(每組自己的看板副本、瀏覽器,互不干擾);CI 的自架機器用 12')
    ap.add_argument('--shard',default='',help=argparse.SUPPRESS)   # 內部用:i/N,只跑第 i 組
    ap.add_argument('--fast',action='store_true',
                    help='改介面時自己先跑的快版:跳過慢檢查;搭配 --only 時仍執行指定項目。'
                         'CI 一律跑完整版,不准用這個')
    a=ap.parse_args()
    selected=checks_for_run(a.only,a.fast)
    if not selected:
        sys.exit(f'沒有符合的檢查：--only「{a.only}」；零項檢查不算成功。')
    if a.workers>1 and not a.shard:
        sys.exit(run_shards(a.workers))
    shard,shards=(int(x) for x in a.shard.split('/')) if a.shard else (0,1)
    todo=[x for c in chains(selected)[shard::shards] for x in c]
    if not todo:
        sys.exit(f'分組 {shard+1}/{shards} 沒有分到檢查；零項檢查不算成功。')
    if a.fast:
        if a.only: print(f'快版：保留 --only 指定的 {len(selected)} 條檢查')
        else: print(f'快版:跳過 {len(CHECKS)-len(selected)} 條慢的(完整版才算數,CI 跑完整版)')
    fails=[]; took=[]; t_all=time.time()
    try:
        if shard==0:
            import interview_bank
            interview_bank.selftest()
            check_bank_export_and_history()
            if not a.quiet: print('  ✅ 題庫存檔、Markdown 匯出與資料夾版本紀錄')
    except Exception as e:  # noqa: BLE001 — 檢查本身出錯算這一條沒過,照實列進失敗清單
        fails.append(('題庫存檔與資料夾版本紀錄',str(e)[:160]))
    with ExitStack() as stack:
        if a.board:
            board=os.path.abspath(a.board)
            if not os.path.isfile(board): sys.exit('找不到看板:'+board)
        else:
            import demo   # 示範看板:外殼是 board/ 現在的版本,資料全是假的
            demo_dir=stack.enter_context(tempfile.TemporaryDirectory(prefix='boardcheck-demo-'))
            board=demo.build(os.path.join(demo_dir,'board.html'),int(os.environ.get('JOBSALVO_DEMO_EXTRA') or 0))
        boardcheck_home=stack.enter_context(tempfile.TemporaryDirectory(prefix='boardcheck-home-'))
        stack.enter_context(mock.patch.dict(os.environ,JOBSALVO_HOME=boardcheck_home,
                                            EVIDENCE_TMP=os.path.join(boardcheck_home,'evidence-tmp')))
        preference_note(boardcheck_home)
        flow_off(boardcheck_home)
        skill=os.path.join(boardcheck_home,'custom','skills','board-check.md')
        os.makedirs(os.path.dirname(skill),exist_ok=True)
        with open(skill,'w',encoding='utf-8') as f: f.write('# 看板檢查用 skill\n')
        # 開瀏覽器:本機走 ego(跟產品同一條路),CI 的 Linux 用 Chrome(dev_browser)
        import dev_browser
        page=stack.enter_context(dev_browser.page())
        # PRE 在 server 啟動後才寫資料,副本必須讀同一個隔離 home。
        sb=clean_sandbox(page,board,boardcheck_home)
        stack.callback(sb.close)
        stack.enter_context(mock.patch.dict(os.environ,AGENT_BOARD=sb.copy))
        seed_check_resume(sb.url)
        profiles_path=os.path.join(boardcheck_home,'profiles.json')
        pristine_profiles=open(profiles_path,'rb').read() if os.path.exists(profiles_path) else None
        shot.SB_URL[0]=sb.url
        prelude=HELPERS+'\nif(typeof axe==="undefined"){'+axe_source()+'\n}'   # 檢查用的 T、無障礙檢查 axe
        page.goto(sb.url)
        trace_dir=os.environ.get('BOARD_CHECK_TRACES') or os.path.join(tempfile.gettempdir(),'board-check-traces')
        # 每一串檢查從同一份示範看板開始:前一串改過的卡、封鎖名單不帶到下一串(不然換了分組或順序,後面的檢查就湊不到卡)
        pristine=bd.read_doc(sb.copy)
        for item in todo:
            name,body=item[0],item[1]
            first=not (len(item)>3 and item[3].get('with_previous'))
            step_check=len(item)>3 and item[3].get('step')
            if first and not step_check:
                with bd.live_lock(sb.copy): bd.write_doc(sb.copy,pristine)
                restore_profiles(pristine_profiles)
            profiles=(item[3].get('viewports',['desktop']) if len(item)>3 else [None])
            for profile in profiles:
                t0=time.time()
                try:
                    if step_check:
                        with bd.live_lock(sb.copy): bd.write_doc(sb.copy,pristine)
                        restore_profiles(pristine_profiles)
                    arg=PRE[item[2]](sb.copy) if len(item)>2 else None
                    if step_check:
                        step=item[3]['step']
                        arg={'step':step,'demo':not bool(a.board),'viewport':profile,
                             'budget':STEP_BUDGETS.get(step,{}).get(profile)}
                    # 頁面是載入時讀設定(自動流程開關)的那幾條:先重新載入頁面再跑
                    fresh=sb.url if len(item)>3 and item[3].get('fresh_page') else None
                    if step_check and fresh:
                        # 看板會記住上次分頁;量測指定從首頁出發,先清掉這一個畫面偏好再重載。
                        # 捲動後 400ms 才記畫面(防抖):先等上一條留下的那一下記完,再清,不然重載前又被寫回去
                        page.run("(async function(){await new Promise(function(r){setTimeout(r,500);}); localStorage.removeItem('sts_view');})()",prelude)
                    msg=page.run("(async function(P){%s%s})(%s)"%('await T.clean(); await T.resync();' if first else '',body,json.dumps(arg)),
                                 prelude,profile,fresh)
                except Exception as e:  # noqa: BLE001 — 檢查本身出錯算這一條沒過,照實列進失敗清單
                    options=item[3] if len(item)>3 else {}
                    expected=bool(options.get('expected_reload'))
                    if expected and dev_browser.PAGE_RELOAD_ERROR in str(e):
                        marker=options.get('expected_reload_marker')
                        if marker:
                            try:
                                seen=page.run('sessionStorage.getItem('+json.dumps(marker)+')')
                            except Exception:  # noqa: BLE001 — 頁面已重載時 CDP 可能無法再讀 sessionStorage
                                seen=''
                            msg='' if seen=='yes' else '重整前沒有完成延後刷新條件'
                        else:
                            msg=''
                    else:
                        msg='檢查本身出錯:'+str(e)[:120]
                report=name+(f' ({profile})' if profile is not None and len(profiles)>1 else '')
                if name.startswith('步數:'):
                    try:
                        result=json.loads(msg)
                        step_result=result.get('_stepMeasure')
                        if step_result:
                            msg='；'.join(result.get('failures') or [])
                            budget=step_result.get('budget')
                            suffix=(f"；main 上限 {budget['clicks']} 點、"+(f"{budget['scroll']} px" if budget['scroll'] is not None else '捲動只在 CI 算')) if budget else ''
                            print(f"  📏 {report}：{step_result['clicks']} 點擊、捲動 {step_result['scroll']} px{suffix}")
                    except (TypeError, ValueError, AttributeError):
                        pass
                took.append((time.time()-t0,report))
                if msg:
                    fails.append((report,msg))
                    os.makedirs(trace_dir,exist_ok=True)   # 失敗的那一條留一張當下的截圖
                    try:
                        page.screenshot(os.path.join(trace_dir,f'group{shard+1}-{len(fails):02d}.png'),viewport=profile)
                    except Exception as e:  # noqa: BLE001 — 截不到圖不改這一條的結果,照實記在它的失敗訊息後面
                        fails[-1]=(report,f'{msg}(當下的截圖沒截到:{str(e)[:80]})')
                elif not a.quiet: print(f'  ✅ {report}')
    if a.timing:
        print(f'\n每一條花幾秒(全部 {time.time()-t_all:.0f} 秒,含開沙箱與瀏覽器):')
        for sec,report in sorted(took,reverse=True):
            print(f'  {sec:6.1f}  {report}')
    if fails:
        print('\n看板介面規矩沒守住:')
        for n,m in fails: print(f'  ❌ {n} ← {m}')
        print(f'\n失敗那幾條當下的截圖在 {trace_dir}')
        print('\n(規矩寫在 tools/board_check.py,要改行為先改那裡的檢查,不要偷偷改掉行為。)')
        sys.exit(1)
    if not a.quiet: print('看板介面規矩全過。')

if __name__=='__main__': main()
