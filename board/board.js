
(function(){
  function $(id){return document.getElementById(id);}
  // 介面圖示:全部用同一套單色線條圖示(Lucide 1.0,從 lucide-vue-next 的圖示資料抄來),跟著字的顏色和大小走。
  // 看板是單一檔案、不連外部 CDN,所以路徑直接寫在這裡。
  // 只給看板自己的介面用(分頁、區塊標題、按鈕、標記);卡片內容、agent 或他自己寫的字裡的 emoji 是資料,照原樣顯示。
  // ic() 回傳的是 HTML:只能接在 innerHTML 字串裡,不能再過 esc(),也不能放進 title、placeholder、snack 這類純文字。
  // 要加圖示:到 https://lucide.dev 找名字,把那個圖示 SVG 裡的元素照下面的格式貼進來。
  /*! Lucide 授權(原文照錄)
   * ISC License
   *
   * Copyright (c) for portions of Lucide are held by Cole Bemis 2013-2026 as part of Feather (MIT). All other copyright (c) for Lucide are held by Lucide Contributors 2026.
   *
   * Permission to use, copy, modify, and/or distribute this software for any
   * purpose with or without fee is hereby granted, provided that the above
   * copyright notice and this permission notice appear in all copies.
   *
   * THE SOFTWARE IS PROVIDED "AS IS" AND THE AUTHOR DISCLAIMS ALL WARRANTIES
   * WITH REGARD TO THIS SOFTWARE INCLUDING ALL IMPLIED WARRANTIES OF
   * MERCHANTABILITY AND FITNESS. IN NO EVENT SHALL THE AUTHOR BE LIABLE FOR
   * ANY SPECIAL, DIRECT, INDIRECT, OR CONSEQUENTIAL DAMAGES OR ANY DAMAGES
   * WHATSOEVER RESULTING FROM LOSS OF USE, DATA OR PROFITS, WHETHER IN AN
   * ACTION OF CONTRACT, NEGLIGENCE OR OTHER TORTIOUS ACTION, ARISING OUT OF
   * OR IN CONNECTION WITH THE USE OR PERFORMANCE OF THIS SOFTWARE.
   *
   * ---
   *
   * The MIT License (MIT) (for portions derived from Feather)
   *
   * Copyright (c) 2013-2026 Cole Bemis
   *
   * Permission is hereby granted, free of charge, to any person obtaining a copy
   * of this software and associated documentation files (the "Software"), to deal
   * in the Software without restriction, including without limitation the rights
   * to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
   * copies of the Software, and to permit persons to whom the Software is
   * furnished to do so, subject to the following conditions:
   *
   * The above copyright notice and this permission notice shall be included in all
   * copies or substantial portions of the Software.
   *
   * THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
   * IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
   * FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
   * AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
   * LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
   * OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
   * SOFTWARE.
   */
  var ICONS={
    'archive':'<rect width="20" height="5" x="2" y="3" rx="1"/><path d="M4 8v11a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8"/><path d="M10 12h4"/>',
    'arrow-down':'<path d="M12 5v14"/><path d="m19 12-7 7-7-7"/>',
    'arrow-left':'<path d="m12 19-7-7 7-7"/><path d="M19 12H5"/>',
    'arrow-right':'<path d="M5 12h14"/><path d="m12 5 7 7-7 7"/>',
    'arrow-up':'<path d="m5 12 7-7 7 7"/><path d="M12 19V5"/>',
    'ban':'<circle cx="12" cy="12" r="10"/><path d="M4.929 4.929 19.07 19.071"/>',
    'banknote':'<rect width="20" height="12" x="2" y="6" rx="2"/><circle cx="12" cy="12" r="2"/><path d="M6 12h.01M18 12h.01"/>',
    'bell-off':'<path d="M10.268 21a2 2 0 0 0 3.464 0"/><path d="M17 17H4a1 1 0 0 1-.74-1.673C4.59 13.956 6 12.499 6 8a6 6 0 0 1 .258-1.742"/><path d="m2 2 20 20"/><path d="M8.668 3.01A6 6 0 0 1 18 8c0 2.687.77 4.653 1.707 6.05"/>',
    'book-open':'<path d="M12 7v14"/><path d="M3 18a1 1 0 0 1-1-1V4a1 1 0 0 1 1-1h5a4 4 0 0 1 4 4 4 4 0 0 1 4-4h5a1 1 0 0 1 1 1v13a1 1 0 0 1-1 1h-6a3 3 0 0 0-3 3 3 3 0 0 0-3-3z"/>',
    'bot':'<path d="M12 8V4H8"/><rect width="16" height="12" x="4" y="8" rx="2"/><path d="M2 14h2"/><path d="M20 14h2"/><path d="M15 13v2"/><path d="M9 13v2"/>',
    'building-2':'<path d="M10 12h4"/><path d="M10 8h4"/><path d="M14 21v-3a2 2 0 0 0-4 0v3"/><path d="M6 10H4a2 2 0 0 0-2 2v7a2 2 0 0 0 2 2h16a2 2 0 0 0 2-2V9a2 2 0 0 0-2-2h-2"/><path d="M6 21V5a2 2 0 0 1 2-2h8a2 2 0 0 1 2 2v16"/>',
    'calendar':'<path d="M8 2v4"/><path d="M16 2v4"/><rect width="18" height="18" x="3" y="4" rx="2"/><path d="M3 10h18"/>',
    'chart-column':'<path d="M3 3v16a2 2 0 0 0 2 2h16"/><path d="M18 17V9"/><path d="M13 17V5"/><path d="M8 17v-3"/>',
    'check':'<path d="M20 6 9 17l-5-5"/>',
    'chevron-right':'<path d="m9 18 6-6-6-6"/>',
    'chevron-down':'<path d="m6 9 6 6 6-6"/>',
    'chevron-left':'<path d="m15 18-6-6 6-6"/>',
    'panel-left':'<rect width="18" height="18" x="3" y="3" rx="2"/><path d="M9 3v18"/>',
    'briefcase':'<path d="M16 20V4a2 2 0 0 0-2-2h-4a2 2 0 0 0-2 2v16"/><rect width="20" height="14" x="2" y="6" rx="2"/>',
    'menu':'<path d="M4 6h16"/><path d="M4 12h16"/><path d="M4 18h10"/>',
    'circle':'<circle cx="12" cy="12" r="10"/>',
    'circle-arrow-up':'<circle cx="12" cy="12" r="10"/><path d="m16 12-4-4-4 4"/><path d="M12 16V8"/>',
    'circle-check':'<circle cx="12" cy="12" r="10"/><path d="m9 12 2 2 4-4"/>',
    'circle-question-mark':'<circle cx="12" cy="12" r="10"/><path d="M9.09 9a3 3 0 0 1 5.83 1c0 2-3 3-3 3"/><path d="M12 17h.01"/>',
    'circle-x':'<circle cx="12" cy="12" r="10"/><path d="m15 9-6 6"/><path d="m9 9 6 6"/>',
    'clipboard-list':'<rect width="8" height="4" x="8" y="2" rx="1" ry="1"/><path d="M16 4h2a2 2 0 0 1 2 2v14a2 2 0 0 1-2 2H6a2 2 0 0 1-2-2V6a2 2 0 0 1 2-2h2"/><path d="M12 11h4"/><path d="M12 16h4"/><path d="M8 11h.01"/><path d="M8 16h.01"/>',
    'compass':'<circle cx="12" cy="12" r="10"/><path d="m16.24 7.76-1.804 5.411a2 2 0 0 1-1.265 1.265L7.76 16.24l1.804-5.411a2 2 0 0 1 1.265-1.265z"/>',
    'download':'<path d="M12 15V3"/><path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4"/><path d="m7 10 5 5 5-5"/>',
    'eye':'<path d="M2.062 12.348a1 1 0 0 1 0-.696 10.75 10.75 0 0 1 19.876 0 1 1 0 0 1 0 .696 10.75 10.75 0 0 1-19.876 0"/><circle cx="12" cy="12" r="3"/>',
    'file-pen-line':'<path d="M14.364 13.634a2 2 0 0 0-.506.854l-.837 2.87a.5.5 0 0 0 .62.62l2.87-.837a2 2 0 0 0 .854-.506l4.013-4.009a1 1 0 0 0-3.004-3.004z"/><path d="M14.487 7.858A1 1 0 0 1 14 7V2"/><path d="M20 19.645V20a2 2 0 0 1-2 2H6a2 2 0 0 1-2-2V4a2 2 0 0 1 2-2h8a2.4 2.4 0 0 1 1.704.706l2.516 2.516"/><path d="M8 18h1"/>',
    'file-text':'<path d="M6 22a2 2 0 0 1-2-2V4a2 2 0 0 1 2-2h8a2.4 2.4 0 0 1 1.704.706l3.588 3.588A2.4 2.4 0 0 1 20 8v12a2 2 0 0 1-2 2z"/><path d="M14 2v5a1 1 0 0 0 1 1h5"/><path d="M10 9H8"/><path d="M16 13H8"/><path d="M16 17H8"/>',
    'folder':'<path d="M20 20a2 2 0 0 0 2-2V8a2 2 0 0 0-2-2h-7.9a2 2 0 0 1-1.69-.9L9.6 3.9A2 2 0 0 0 7.93 3H4a2 2 0 0 0-2 2v13a2 2 0 0 0 2 2Z"/>',
    'ghost':'<path d="M9 10h.01"/><path d="M15 10h.01"/><path d="M12 2a8 8 0 0 0-8 8v12l3-3 2.5 2.5L12 19l2.5 2.5L17 19l3 3V10a8 8 0 0 0-8-8z"/>',
    'hand':'<path d="M18 11V6a2 2 0 0 0-2-2a2 2 0 0 0-2 2"/><path d="M14 10V4a2 2 0 0 0-2-2a2 2 0 0 0-2 2v2"/><path d="M10 10.5V6a2 2 0 0 0-2-2a2 2 0 0 0-2 2v8"/><path d="M18 8a2 2 0 1 1 4 0v6a8 8 0 0 1-8 8h-2c-2.8 0-4.5-.86-5.99-2.34l-3.6-3.6a2 2 0 0 1 2.83-2.82L7 15"/>',
    'handshake':'<path d="m11 17 2 2a1 1 0 1 0 3-3"/><path d="m14 14 2.5 2.5a1 1 0 1 0 3-3l-3.88-3.88a3 3 0 0 0-4.24 0l-.88.88a1 1 0 1 1-3-3l2.81-2.81a5.79 5.79 0 0 1 7.06-.87l.47.28a2 2 0 0 0 1.42.25L21 4"/><path d="m21 3 1 11h-2"/><path d="M3 3 2 14l6.5 6.5a1 1 0 1 0 3-3"/><path d="M3 4h8"/>',
    'hourglass':'<path d="M5 22h14"/><path d="M5 2h14"/><path d="M17 22v-4.172a2 2 0 0 0-.586-1.414L12 12l-4.414 4.414A2 2 0 0 0 7 17.828V22"/><path d="M7 2v4.172a2 2 0 0 0 .586 1.414L12 12l4.414-4.414A2 2 0 0 0 17 6.172V2"/>',
    'info':'<circle cx="12" cy="12" r="10"/><path d="M12 16v-4"/><path d="M12 8h.01"/>',
    'library':'<path d="m16 6 4 14"/><path d="M12 6v14"/><path d="M8 8v12"/><path d="M4 4v16"/>',
    'link':'<path d="M10 13a5 5 0 0 0 7.54.54l3-3a5 5 0 0 0-7.07-7.07l-1.72 1.71"/><path d="M14 11a5 5 0 0 0-7.54-.54l-3 3a5 5 0 0 0 7.07 7.07l1.71-1.71"/>',
    'list':'<path d="M3 5h.01"/><path d="M3 12h.01"/><path d="M3 19h.01"/><path d="M8 5h13"/><path d="M8 12h13"/><path d="M8 19h13"/>',
    'list-checks':'<path d="M13 5h8"/><path d="M13 12h8"/><path d="M13 19h8"/><path d="m3 17 2 2 4-4"/><path d="m3 7 2 2 4-4"/>',
    'lock':'<rect width="18" height="11" x="3" y="11" rx="2" ry="2"/><path d="M7 11V7a5 5 0 0 1 10 0v4"/>',
    'mail':'<path d="m22 7-8.991 5.727a2 2 0 0 1-2.009 0L2 7"/><rect x="2" y="4" width="20" height="16" rx="2"/>',
    'map-pin':'<path d="M20 10c0 4.993-5.539 10.193-7.399 11.799a1 1 0 0 1-1.202 0C9.539 20.193 4 14.993 4 10a8 8 0 0 1 16 0"/><circle cx="12" cy="10" r="3"/>',
    'megaphone':'<path d="M11 6a13 13 0 0 0 8.4-2.8A1 1 0 0 1 21 4v12a1 1 0 0 1-1.6.8A13 13 0 0 0 11 14H5a2 2 0 0 1-2-2V8a2 2 0 0 1 2-2z"/><path d="M6 14a12 12 0 0 0 2.4 7.2 2 2 0 0 0 3.2-2.4A8 8 0 0 1 10 14"/><path d="M8 6v8"/>',
    'meh':'<circle cx="12" cy="12" r="10"/><line x1="8" x2="16" y1="15" y2="15"/><line x1="9" x2="9.01" y1="9" y2="9"/><line x1="15" x2="15.01" y1="9" y2="9"/>',
    'messages-square':'<path d="M16 10a2 2 0 0 1-2 2H6.828a2 2 0 0 0-1.414.586l-2.202 2.202A.71.71 0 0 1 2 14.286V4a2 2 0 0 1 2-2h10a2 2 0 0 1 2 2z"/><path d="M20 9a2 2 0 0 1 2 2v10.286a.71.71 0 0 1-1.212.502l-2.202-2.202A2 2 0 0 0 17.172 19H10a2 2 0 0 1-2-2v-1"/>',
    'mic':'<path d="M12 19v3"/><path d="M19 10v2a7 7 0 0 1-14 0v-2"/><rect x="9" y="2" width="6" height="13" rx="3"/>',
    'octagon-x':'<path d="m15 9-6 6"/><path d="M2.586 16.726A2 2 0 0 1 2 15.312V8.688a2 2 0 0 1 .586-1.414l4.688-4.688A2 2 0 0 1 8.688 2h6.624a2 2 0 0 1 1.414.586l4.688 4.688A2 2 0 0 1 22 8.688v6.624a2 2 0 0 1-.586 1.414l-4.688 4.688a2 2 0 0 1-1.414.586H8.688a2 2 0 0 1-1.414-.586z"/><path d="m9 9 6 6"/>',
    'palette':'<path d="M12 22a1 1 0 0 1 0-20 10 9 0 0 1 10 9 5 5 0 0 1-5 5h-2.25a1.75 1.75 0 0 0-1.4 2.8l.3.4a1.75 1.75 0 0 1-1.4 2.8z"/><circle cx="13.5" cy="6.5" r=".5" fill="currentColor"/><circle cx="17.5" cy="10.5" r=".5" fill="currentColor"/><circle cx="6.5" cy="12.5" r=".5" fill="currentColor"/><circle cx="8.5" cy="7.5" r=".5" fill="currentColor"/>',
    'paperclip':'<path d="m16 6-8.414 8.586a2 2 0 0 0 2.829 2.829l8.414-8.586a4 4 0 1 0-5.657-5.657l-8.379 8.551a6 6 0 1 0 8.485 8.485l8.379-8.551"/>',
    'party-popper':'<path d="M5.8 11.3 2 22l10.7-3.79"/><path d="M4 3h.01"/><path d="M22 8h.01"/><path d="M15 2h.01"/><path d="M22 20h.01"/><path d="m22 2-2.24.75a2.9 2.9 0 0 0-1.96 3.12c.1.86-.57 1.63-1.45 1.63h-.38c-.86 0-1.6.6-1.76 1.44L14 10"/><path d="m22 13-.82-.33c-.86-.34-1.82.2-1.98 1.11c-.11.7-.72 1.22-1.43 1.22H17"/><path d="m11 2 .33.82c.34.86-.2 1.82-1.11 1.98C9.52 4.9 9 5.52 9 6.23V7"/><path d="M11 13c1.93 1.93 2.83 4.17 2 5-.83.83-3.07-.07-5-2-1.93-1.93-2.83-4.17-2-5 .83-.83 3.07.07 5 2Z"/>',
    'pause':'<rect x="14" y="3" width="5" height="18" rx="1"/><rect x="5" y="3" width="5" height="18" rx="1"/>',
    'pen-line':'<path d="M13 21h8"/><path d="M21.174 6.812a1 1 0 0 0-3.986-3.987L3.842 16.174a2 2 0 0 0-.5.83l-1.321 4.352a.5.5 0 0 0 .623.622l4.353-1.32a2 2 0 0 0 .83-.497z"/>',
    'pencil':'<path d="M21.174 6.812a1 1 0 0 0-3.986-3.987L3.842 16.174a2 2 0 0 0-.5.83l-1.321 4.352a.5.5 0 0 0 .623.622l4.353-1.32a2 2 0 0 0 .83-.497z"/><path d="m15 5 4 4"/>',
    'play':'<path d="M5 5a2 2 0 0 1 3.008-1.728l11.997 6.998a2 2 0 0 1 .003 3.458l-12 7A2 2 0 0 1 5 19z"/>',
    'plus':'<path d="M5 12h14"/><path d="M12 5v14"/>',
    'refresh-cw':'<path d="M3 12a9 9 0 0 1 9-9 9.75 9.75 0 0 1 6.74 2.74L21 8"/><path d="M21 3v5h-5"/><path d="M21 12a9 9 0 0 1-9 9 9.75 9.75 0 0 1-6.74-2.74L3 16"/><path d="M8 16H3v5"/>',
    'repeat':'<path d="m17 2 4 4-4 4"/><path d="M3 11v-1a4 4 0 0 1 4-4h14"/><path d="m7 22-4-4 4-4"/><path d="M21 13v1a4 4 0 0 1-4 4H3"/>',
    'rocket':'<path d="M12 15v5s3.03-.55 4-2c1.08-1.62 0-5 0-5"/><path d="M4.5 16.5c-1.5 1.26-2 5-2 5s3.74-.5 5-2c.71-.84.7-2.13-.09-2.91a2.18 2.18 0 0 0-2.91-.09"/><path d="M9 12a22 22 0 0 1 2-3.95A12.88 12.88 0 0 1 22 2c0 2.72-.78 7.5-6 11a22.4 22.4 0 0 1-4 2z"/><path d="M9 12H4s.55-3.03 2-4c1.62-1.08 5 .05 5 .05"/>',
    'save':'<path d="M15.2 3a2 2 0 0 1 1.4.6l3.8 3.8a2 2 0 0 1 .6 1.4V19a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2z"/><path d="M17 21v-7a1 1 0 0 0-1-1H8a1 1 0 0 0-1 1v7"/><path d="M7 3v4a1 1 0 0 0 1 1h7"/>',
    'scale':'<path d="M12 3v18"/><path d="m19 8 3 8a5 5 0 0 1-6 0zV7"/><path d="M3 7h1a17 17 0 0 0 8-2 17 17 0 0 0 8 2h1"/><path d="m5 8 3 8a5 5 0 0 1-6 0zV7"/><path d="M7 21h10"/>',
    'search':'<path d="m21 21-4.34-4.34"/><circle cx="11" cy="11" r="8"/>',
    'send':'<path d="M14.536 21.686a.5.5 0 0 0 .937-.024l6.5-19a.496.496 0 0 0-.635-.635l-19 6.5a.5.5 0 0 0-.024.937l7.93 3.18a2 2 0 0 1 1.112 1.11z"/><path d="m21.854 2.147-10.94 10.939"/>',
    'settings':'<path d="M9.671 4.136a2.34 2.34 0 0 1 4.659 0 2.34 2.34 0 0 0 3.319 1.915 2.34 2.34 0 0 1 2.33 4.033 2.34 2.34 0 0 0 0 3.831 2.34 2.34 0 0 1-2.33 4.033 2.34 2.34 0 0 0-3.319 1.915 2.34 2.34 0 0 1-4.659 0 2.34 2.34 0 0 0-3.32-1.915 2.34 2.34 0 0 1-2.33-4.033 2.34 2.34 0 0 0 0-3.831A2.34 2.34 0 0 1 6.35 6.051a2.34 2.34 0 0 0 3.319-1.915"/><circle cx="12" cy="12" r="3"/>',
    'sparkles':'<path d="M11.017 2.814a1 1 0 0 1 1.966 0l1.051 5.558a2 2 0 0 0 1.594 1.594l5.558 1.051a1 1 0 0 1 0 1.966l-5.558 1.051a2 2 0 0 0-1.594 1.594l-1.051 5.558a1 1 0 0 1-1.966 0l-1.051-5.558a2 2 0 0 0-1.594-1.594l-5.558-1.051a1 1 0 0 1 0-1.966l5.558-1.051a2 2 0 0 0 1.594-1.594z"/><path d="M20 2v4"/><path d="M22 4h-4"/><circle cx="4" cy="20" r="2"/>',
    'sprout':'<path d="M14 9.536V7a4 4 0 0 1 4-4h1.5a.5.5 0 0 1 .5.5V5a4 4 0 0 1-4 4 4 4 0 0 0-4 4c0 2 1 3 1 5a5 5 0 0 1-1 3"/><path d="M4 9a5 5 0 0 1 8 4 5 5 0 0 1-8-4"/><path d="M5 21h14"/>',
    'square':'<rect width="18" height="18" x="3" y="3" rx="2"/>',
    'stethoscope':'<path d="M11 2v2"/><path d="M5 2v2"/><path d="M5 3H4a2 2 0 0 0-2 2v4a6 6 0 0 0 12 0V5a2 2 0 0 0-2-2h-1"/><path d="M8 15a6 6 0 0 0 12 0v-3"/><circle cx="20" cy="10" r="2"/>',
    'target':'<circle cx="12" cy="12" r="10"/><circle cx="12" cy="12" r="6"/><circle cx="12" cy="12" r="2"/>',
    'thumbs-down':'<path d="M9 18.12 10 14H4.17a2 2 0 0 1-1.92-2.56l2.33-8A2 2 0 0 1 6.5 2H20a2 2 0 0 1 2 2v8a2 2 0 0 1-2 2h-2.76a2 2 0 0 0-1.79 1.11L12 22a3.13 3.13 0 0 1-3-3.88Z"/><path d="M17 14V2"/>',
    'thumbs-up':'<path d="M15 5.88 14 10h5.83a2 2 0 0 1 1.92 2.56l-2.33 8A2 2 0 0 1 17.5 22H4a2 2 0 0 1-2-2v-8a2 2 0 0 1 2-2h2.76a2 2 0 0 0 1.79-1.11L12 2a3.13 3.13 0 0 1 3 3.88Z"/><path d="M7 10v12"/>',
    'timer':'<line x1="10" x2="14" y1="2" y2="2"/><line x1="12" x2="15" y1="14" y2="11"/><circle cx="12" cy="14" r="8"/>',
    'trash-2':'<path d="M10 11v6"/><path d="M14 11v6"/><path d="M19 6v14a2 2 0 0 1-2 2H7a2 2 0 0 1-2-2V6"/><path d="M3 6h18"/><path d="M8 6V4a2 2 0 0 1 2-2h4a2 2 0 0 1 2 2v2"/>',
    'trending-up':'<path d="M16 7h6v6"/><path d="m22 7-8.5 8.5-5-5L2 17"/>',
    'triangle-alert':'<path d="m21.73 18-8-14a2 2 0 0 0-3.48 0l-8 14A2 2 0 0 0 4 21h16a2 2 0 0 0 1.73-3"/><path d="M12 9v4"/><path d="M12 17h.01"/>',
    'undo-2':'<path d="M9 14 4 9l5-5"/><path d="M4 9h10.5a5.5 5.5 0 0 1 5.5 5.5a5.5 5.5 0 0 1-5.5 5.5H11"/>',
    'wand-sparkles':'<path d="m21.64 3.64-1.28-1.28a1.21 1.21 0 0 0-1.72 0L2.36 18.64a1.21 1.21 0 0 0 0 1.72l1.28 1.28a1.2 1.2 0 0 0 1.72 0L21.64 5.36a1.2 1.2 0 0 0 0-1.72"/><path d="m14 7 3 3"/><path d="M5 6v4"/><path d="M19 14v4"/><path d="M10 2v2"/><path d="M7 8H3"/><path d="M21 16h-4"/><path d="M11 3H9"/>',
    'wrench':'<path d="M14.7 6.3a1 1 0 0 0 0 1.4l1.6 1.6a1 1 0 0 0 1.4 0l3.106-3.105c.32-.322.863-.22.983.218a6 6 0 0 1-8.259 7.057l-7.91 7.91a1 1 0 0 1-2.999-3l7.91-7.91a6 6 0 0 1 7.057-8.259c.438.12.54.662.219.984z"/>',
    'x':'<path d="M18 6 6 18"/><path d="m6 6 12 12"/>'
  };
  function ic(n){return '<svg class="ic" data-i="'+n+'" viewBox="0 0 24 24" aria-hidden="true">'+(ICONS[n]||'')+'</svg>';}
  // jobsalvo 標誌(#660):job 黑、salvo 紅;l 是斜架在 v 上的砲管、最後的 o 是砲車輪子,砲口正前方噴出一條淡煙、射出三張排成扇形的履歷。
  // job、sa 是正文的字(不用另外的字型);砲管、v、輪子、煙、履歷是圖,圖的單位是 48px 字下的像素、y=80 是基線
  function _res(t){return '<g transform="'+t+'"><rect width="14" height="18" rx="2.2"/><rect class="w" x="2.8" y="2.8" width="4.4" height="4.4" rx=".8"/>'+
    '<rect class="w" x="2.8" y="10" width="8.4" height="1.8" rx=".9"/><rect class="w" x="2.8" y="13.3" width="6" height="1.6" rx=".8" opacity=".8"/></g>';}
  // 射出去的東西:砲口沿砲管方向一串越來越小的煙點,加三張履歷。文字標誌和小圖示共用這一份
  var SHOT='<g opacity=".3"><circle cx="174.5" cy="23.8" r="1.9"/><circle cx="176.9" cy="20.6" r="1.6"/><circle cx="179.3" cy="17.4" r="1.35"/>'+
    '<circle cx="181.7" cy="14.2" r="1.1"/><circle cx="184.1" cy="11" r=".9"/></g>'+
    _res('translate(192.9 -3.8) scale(.8) rotate(-30 7 9)')+_res('translate(184.4 -10.9) scale(.8) rotate(-10 7 9)')+_res('translate(174 -14.7) scale(.8) rotate(10 7 9)');
  var LOGO='<span class="logo" role="img" aria-label="jobsalvo"><span aria-hidden="true">job<span class="logo-r">sa</span></span>'+
    '<svg class="logo-c" viewBox="128 -16 80 108" aria-hidden="true"><path d="M151 54h7.5l4.5 14 4.5-14h7.5l-8.5 26h-7z"/>'+
    '<g transform="rotate(-53 151 55)"><rect x="119" y="50" width="64" height="10" rx="2"/><rect x="179" y="47" width="6" height="16" rx="1.5"/></g>'+
    '<g fill="none" stroke="var(--brand)"><circle cx="191" cy="67" r="10.5" stroke-width="7"/><path d="M191 59V75M183 67H199" stroke-width="2.2" stroke-linecap="round"/></g>'+
    SHOT+'</svg></span>';
  // 小圖示:就是射出去的那一份(煙加三張履歷)。側欄收成窄欄時放這個(32px),瀏覽器分頁小圖示也是同一張
  var MARK_IN='<g class="b">'+SHOT+'</g>';
  var MARK='<svg class="logo-mark" viewBox="164 -21 52 52" role="img" aria-label="jobsalvo">'+MARK_IN+'</svg>';
  (function(){var l=document.createElement('link'); l.rel='icon'; l.type='image/svg+xml';
    l.href='data:image/svg+xml,'+encodeURIComponent('<svg xmlns="http://www.w3.org/2000/svg" viewBox="164 -21 52 52"><style>.b{fill:#b8322a}.w{fill:#fff}'+
      '@media (prefers-color-scheme:dark){.b{fill:#d9584a}.w{fill:#151514}}</style>'+MARK_IN+'</svg>');
    document.head.appendChild(l);})();
  // 後台送來的字前面那個圖示(下一步的 ic 欄):字本身不帶空白,間距用 CSS 補,畫面上的字才跟後台一字不差
  function icLead(n){return n&&ICONS[n]?'<svg class="ic lead" data-i="'+n+'" viewBox="0 0 24 24" aria-hidden="true">'+ICONS[n]+'</svg>':'';}
  // 外觀:淺色、深色、跟系統(預設)。選擇記在這個瀏覽器的 localStorage;讀不到、寫不進去就跟系統。
  // CSS 只認 <html data-theme="dark">(深色 token 在 board.css 的 :root[data-theme="dark"]),跟系統時照 prefers-color-scheme 換算,系統一切換就跟著變
  var THEME_KEY='jobsalvo.theme', SYS_DARK=window.matchMedia('(prefers-color-scheme: dark)'), THEME='system';
  try{var _t=localStorage.getItem(THEME_KEY); if(_t==='light'||_t==='dark')THEME=_t;}catch(e){}
  function applyTheme(){document.documentElement.setAttribute('data-theme',THEME==='system'?(SYS_DARK.matches?'dark':'light'):THEME);
    [].forEach.call(document.querySelectorAll('[data-themeset]'),function(b){b.setAttribute('aria-pressed',String(b.getAttribute('data-themeset')===THEME));});}
  function themeSegHTML(){return '<div class="theme-seg" role="group" aria-label="外觀">'+[['light','淺色'],['dark','深色'],['system','跟系統']].map(function(o){
    return '<button type="button" data-themeset="'+o[0]+'" aria-pressed="'+(THEME===o[0])+'">'+o[1]+'</button>';}).join('')+'</div>';}
  SYS_DARK.addEventListener('change',applyTheme);
  document.addEventListener('click',function(e){var b=e.target.closest&&e.target.closest('[data-themeset]'); if(!b)return;
    THEME=b.getAttribute('data-themeset'); try{localStorage.setItem(THEME_KEY,THEME);}catch(e2){} applyTheme();});
  applyTheme();
  var D=JSON.parse($('data-jobs').textContent);
  var SERVER_VERSION=D.server_version||null, SERVER_RELOAD_PENDING=false;
  var FB=JSON.parse($('data-fb').textContent||'{}');
  var jobs=D.jobs, catIcon=D.catIcon, catOrder=D.catOrder;
  // 設定(jobsalvo.json,在「⚙ 設定」頁改)由伺服器送頁面時注入 D.cfg:agent 名字、語言、履歷清單、類別、標籤。
  // 簡體介面:設定裡「你看得懂的」選简体中文(zh-CN),伺服器把繁→簡字典(OpenCC tw2sp)附在 cfg.zh_tables。
  // 只轉畫面上的字(文字、提示、標題、彈窗),程式與資料都不轉:程式裡有拿中文比對資料的地方,
  // 資料轉了再存回去版本會對不上。輸入框裡的字是他自己打的,也不動。
  (function zhView(T){if(!T)return; document.documentElement.lang='zh-Hans';
    // done:轉出來的結果。畫面上的字被換掉會再觸發一次,轉過的不能再轉:「文件夹」再過一次台灣用詞表會變「文档夹」
    var CJK=/[\u3400-\u9fff\uf900-\ufaff]/, memo=new Map(), done=new Set();
    function conv(t){if(!t||!CJK.test(t)||done.has(t))return t; var r=memo.get(t); if(r!==undefined)return r; r=t;
      T.forEach(function(st){var tb=st[0], L=st[1], out='', i=0, n=r.length;
        while(i<n){var k=Math.min(L,n-i), hit=null;
          for(;k>0;k--){var v=tb[r.substr(i,k)]; if(v!==undefined){hit=v;break;}}
          if(hit!==null){out+=hit; i+=k;} else {out+=r[i]; i++;}}
        r=out;});
      if(memo.size>20000){memo.clear(); done.clear();} memo.set(t,r); done.add(r); return r;}
    var SKIP=/^(SCRIPT|STYLE|TEXTAREA|CODE|PRE)$/, ATTR=['title','placeholder','aria-label','data-tip','data-short'];
    function skip(el){for(;el&&el.nodeType===1;el=el.parentNode){if(SKIP.test(el.tagName)||el.isContentEditable)return true;}return false;}
    function text(nd){var p=nd.parentNode; if(!p||skip(p))return; var c=conv(nd.data); if(c!==nd.data)nd.data=c;}
    function attrs(el){ATTR.forEach(function(a){var v=el.getAttribute&&el.getAttribute(a); if(v){var c=conv(v); if(c!==v)el.setAttribute(a,c);}});}
    function walk(root){if(root.nodeType===3){text(root);return;} if(root.nodeType!==1||skip(root))return; attrs(root);
      var w=document.createTreeWalker(root,NodeFilter.SHOW_ELEMENT|NodeFilter.SHOW_TEXT), nd;
      while((nd=w.nextNode())){if(nd.nodeType===3)text(nd); else if(!skip(nd))attrs(nd);}}
    new MutationObserver(function(ms){ms.forEach(function(m){
      if(m.type==='characterData')text(m.target);
      else if(m.type==='attributes')attrs(m.target);
      else m.addedNodes.forEach(walk);});})
      .observe(document.documentElement,{childList:true,subtree:true,characterData:true,attributes:true,attributeFilter:ATTR});
    walk(document.body); document.title=conv(document.title);
    ['alert','confirm','prompt'].forEach(function(f){var o=window[f]; window[f]=function(msg){
      var a=[].slice.call(arguments); a[0]=conv(String(msg==null?'':msg)); return o.apply(window,a);};});
  })((D.cfg||{}).zh_tables);
  // 每張卡的要寄的檔案(用哪份履歷、語言、附哪幾份、客製版還是原始檔、還沒辦法決定的原因):後台 ship.card_files 算的,
  // 看板不自己挑。載入時拿到全部;按了版本、語言、收下客製版就當下問那一張(askShip)
  var SHIP=D.ship_files||{};
  // 每張卡的下一步(後台 next_step 算的,docs/adr/0005):「✅ 確認送出」能不能按、忙的卡為什麼不能換檔或離開流程、
  // agent 會不會自己接手(auto:準備、推進、填表、重打;卡上寫「會自動…」只照它,自動流程挑卡也只照它)、
  // 本來會接這次不接的原因(stop)、這張表單在等你的答案(ask)。
  // 看板不自己算,照它畫;載入時拿全部、存檔回傳有變動的卡、輪詢看到版本變了就重拿
  var NEXT=D.next||{};
  function nextOf(id){return NEXT[id]||{};}
  function autoDo(id){return (nextOf(id).auto||{}).do||'';}
  // 「✅ 確認送出」不能按的原因(null = 可以按);後台收到確認也照這一句擋
  function confirmWhy(id){var c=nextOf(id).confirm; return c===undefined?'還沒拿到這張的下一步,等一下會自己更新':c;}
  var CFG=D.cfg||{}, AGENT=String(CFG.agent||'Agent').replace(/[<>&"']/g,''), LANGS=CFG.langs||['zh','en'], RESUMES=CFG.resumes||[];
  var CATS=(CFG.categories&&CFG.categories.length)?CFG.categories:[{name:'其他',icon:'•',match:''}];
  var TAGS=CFG.tags||[];
  // 流程設定(⚙ 設定 → 🔁 自動流程):按 👍 就加入準備、準備區／可投遞／填表自動往下跑(tools/autopilot.py)
  var FLOW=CFG.flow||{};
  catOrder=CATS.map(function(c){return c.name;});
  catIcon={}; CATS.forEach(function(c){catIcon[c.name]=c.icon||'•';});
  function _b(j){return ((j.target||'')+' '+(j.note||'')+' '+(j.ammo||'')).toLowerCase();}
  function normalizedCardName(j){return cardName(j).replace(/[（(][^）)]*[）)]/g,'').replace(/·/g,' ').trim().toLowerCase();}
  function _rx(p){try{return p?new RegExp(p,'i'):null;}catch(e){return null;}}
  var _CRX=CATS.map(function(c){return _rx(c.match);}), _TRX=TAGS.map(function(t){return _rx(t.match);});
  // 類別是單一軸(這份工作在做什麼):依序比職稱,都沒中再比內文;都沒中就是最後一個。
  function wt(j){var t=normalizedCardName(j),b=_b(j),i;
    for(i=0;i<CATS.length;i++)if(_CRX[i]&&_CRX[i].test(t))return CATS[i].name;
    for(i=0;i<CATS.length;i++)if(_CRX[i]&&_CRX[i].test(b))return CATS[i].name;
    return CATS[CATS.length-1].name;}
  // 顯示用的類別:使用者在卡上改過的(fb.cat)優先,其次 agent 找缺時判的(j.cat,要在設定的類別裡),最後才是關鍵字。
  function catOf(j){var f=FB[j.id]||{};
    if(f.cat&&catOrder.indexOf(f.cat)>=0)return f.cat;
    if(j.cat&&catOrder.indexOf(j.cat)>=0)return j.cat;
    return wt(j);}
  // 標籤跟類別正交,一張卡可以有好幾個。
  function tagsOf(j){var b=_b(j),t=[];
    for(var i=0;i<TAGS.length;i++)if(_TRX[i]&&_TRX[i].test(b))t.push(TAGS[i].name);
    return t;}
  var dirty={}, active='none', activeCat='all', activeFacet='', searchQuery='';
  var justMarked={};   // 這一輪剛標過的:先留在畫面上,切分頁或重整才收起來
  // 「我剛才在看哪裡」要跨重整記住:哪個分頁、哪一類、哪個標籤、搜尋什麼、捲到哪。
  // 這是內容位置,跟頂部那些控制面板不同(面板每次都關著)。
  var VIEW_KEY='sts_view', _restoreY=0;
  // 「自動展開公司」只在他這次自己動了篩選、而且結果夠少的時候才做。
  // 以前只要有條件生效就全展開,加上我又記住上次的篩選,於是一重整=條件還原=整片攤開。
  // 重整永遠從收起來開始,這是他要的預設。
  var userFiltered=false;
  function saveView(){
    try{localStorage.setItem(VIEW_KEY,JSON.stringify({a:active,c:activeCat,f:activeFacet,q:searchQuery,
      y:Math.round(window.pageYOffset||document.documentElement.scrollTop||0)}));}catch(e){}
  }
  // ---- 開合:整個看板只有這一種 ----
  // 公司列、頂部面板(參考資料/答案庫/履歷/找新職缺/成效)、答案庫每一條、卡片裡的「詳細」,
  // 全部是同一個 <details class="fold">:同一個箭頭(左邊,打開轉朝下)、點整列開合、預設收起。
  // 開合只在這一次瀏覽期間記著(重畫不會收掉他開的那個),不寫進瀏覽器:記住的話第一屏
  // 會「有時候開有時候關」。規矩是:永遠預設關起來,想看的人自己點開。
  // 以前每一塊各寫一套(箭頭有左有右、有的用 ▾▴ 字、有的記進瀏覽器、有的每次重畫就收掉),
  // 他看得出來同樣是開合卻長得不一樣:「不應該有各種版本」。
  var FOLD={};   // 開著的 key → 1
  function fold(key,sum,body,o){o=o||{};
    return '<details class="fold'+(o.cls?' '+o.cls:'')+'" data-fold="'+escA(key)+'"'+(o.id?' id="'+o.id+'"':'')+
      (o.attr||'')+(FOLD[key]?' open':'')+'><summary class="fold-h'+(o.hcls?' '+o.hcls:'')+'"'+(o.hattr||'')+'>'+
      sum+'</summary>'+body+'</details>';}
  // toggle 不冒泡,所以在 document 上用捕捉階段收;#app 外面的履歷、找新職缺也收得到。
  document.addEventListener('toggle',function(e){
    var d=e.target; if(!d||d.tagName!=='DETAILS'||!d.classList.contains('fold'))return;
    var k=d.getAttribute('data-fold'); if(d.open)FOLD[k]=1; else delete FOLD[k];
    if(d.open){if(d.classList.contains('cogrp'))fillCo(d); autogrowAll(d);}
    else if(d.classList.contains('ansrow')&&ansPurgeBlank(d.getAttribute('data-k'))){renderAll(); refreshBar();}
  },true);
  // ---- 篩選條件一張表 ----
  // 選單、張數、判斷、空頁說明、常用條件都照這張表走,加一種篩選只加一列。
  // 有 opts 的是門檻(現成幾個加自己填,一次一個);沒有的是分類(選項照卡上有的值列,可複選)。more:收在「更多條件」。
  // 值 0(分類是空的)=不限、-2=只看查不到的;get 回 null 或空的=查不到。選了門檻查不到的會被排掉,
  // 所以給「查不到」讓他單獨看那批,也能勾「查不到的也留著」,不要讓它們無聲消失。
  // 主流(Indeed/LinkedIn/Cake)只給正面的時間窗,沒有「超過 N 天」;「掛很久」是排序的事(見 SORTS 的「開最久」)。
  var FILTERS=[
    {k:'range',l:'進板',long:'進板時間',unit:'天內',opts:[[1,'今天'],[3,'3 天內'],[7,'7 天內'],[30,'30 天內'],[-3,'躺超過兩週'],[0,'全部']],
      get:function(j){return daysSince(j.added);},ok:function(n,v,j){return v===-3?isStale(j):n<v;}},   // 今天=0 天前,所以「今天」用 <1
    {k:'open',l:'上架',long:'上架多久',unit:'天內',opts:[[7,'7 天內'],[30,'30 天內'],[90,'90 天內'],[-2,'查不到'],[0,'不限']],
      get:function(j){return daysSince(j.posted_at);},ok:function(n,v){return n<=v;}},
    {k:'crowd',l:'應徵人數',unit:'人以下',opts:[[5,'5 人以下'],[10,'10 人以下'],[25,'25 人以下'],[50,'50 人以下'],[-2,'查不到'],[0,'不限']],
      get:crowdOf,ok:function(n,v){return n<=v;}},
    {k:'pay',l:'月薪',unit:'元以上',more:1,opts:[[40000,'4 萬以上'],[60000,'6 萬以上'],[80000,'8 萬以上'],[100000,'10 萬以上'],[-2,'沒寫或外幣'],[0,'不限']],
      get:function(j){var f=j.facets||{};   // salary_month 是程式換好的新台幣;舊卡只有平台給的月薪,幣別不是台幣的比不了
        return f.salary_month||(f.salary_currency==='TWD'&&f.salary_min_month)||null;},ok:function(n,v){return n>=v;}},
    {k:'experience',l:'經驗',more:1},{k:'education',l:'學歷',more:1},{k:'location',l:'地區',more:1},
    {k:'workplace',l:'上班方式',more:1},{k:'employment',l:'聘用型態',more:1}];
  var FACET_WORD={remote:'遠端',hybrid:'混合',onsite:'現場',fulltime:'全職',parttime:'兼職',contract:'約聘',internship:'實習'};
  FILTERS.forEach(function(f){if(!f.opts)f.get=function(j){var v=(j.facets||{})[f.k];
    return [].concat(v||[]).map(function(x){return FACET_WORD[x]||String(x);})
      .filter(function(x){return /^[^{<]{1,40}$/.test(x);});};});   // 早期版本把整段 JSON、HTML 存進來過,那種當查不到
  function filterOf(k){return FILTERS.filter(function(f){return f.k===k;})[0];}
  var FV={}, FU={}, MOREF=false;   // FV:每一種現在的值;FU:「查不到的也留著」;MOREF:「更多條件」攤開了沒
  function readFilter(f,raw){if(f.opts)return parseInt(raw,10)||0;
    try{var v=typeof raw==='string'?JSON.parse(raw||'[]'):raw; return Array.isArray(v)?v.map(String):[];}catch(e){return [];}}
  FILTERS.forEach(function(f){var raw=''; try{raw=localStorage.getItem('sts_'+f.k)||'';}catch(e){} FV[f.k]=readFilter(f,raw);});
  try{FU=JSON.parse(localStorage.getItem('sts_unknown')||'{}')||{};}catch(e){}
  function saveFilters(){try{FILTERS.forEach(function(f){localStorage.setItem('sts_'+f.k,f.opts?String(FV[f.k]):JSON.stringify(FV[f.k]));});
    localStorage.setItem('sts_unknown',JSON.stringify(FU)); localStorage.setItem('sts_sort',sortBy);}catch(e){}}
  function filterOn(f){return f.opts?!!FV[f.k]:FV[f.k].length>0;}
  function filterMiss(f,j){var x=f.get(j); return f.opts?x===null:!x.length;}
  function filterOk(f,j){
    if(!filterOn(f))return true;
    var v=FV[f.k], x=f.get(j), miss=filterMiss(f,j);
    if(!f.opts)return v.some(function(w){return w==='-2'?miss:x.indexOf(w)>=0;});
    if(v===-2)return miss;
    return miss?!!FU[f.k]:f.ok(x,v,j);}
  function filtersOk(j,skip){return FILTERS.every(function(f){return f===skip||filterOk(f,j);});}
  function filterText(f){var v=FV[f.k];
    if(!f.opts)return v.map(function(w){return w==='-2'?'查不到':w;}).join('、')||'不限';
    var o=f.opts.filter(function(x){return x[0]===v;})[0];
    return (o?o[1]:v+' '+f.unit)+(v>0&&FU[f.k]?'(含查不到)':'');}
  // 排序:以前只有篩選沒有排序,結果新缺被埋在幾百張裡。預設「剛進板的先看」。
  var sortBy='added'; try{sortBy=localStorage.getItem('sts_sort')||'added';}catch(e){}
  var SORTS=[['added','剛進板'],['fit','最可能喜歡'],['odds','喜歡又有機會'],['posted','剛上架'],['oldest','開最久'],['few','應徵少'],['co','公司']];
  // 應徵人數的上限:找缺 agent 交的整數(applicants;舊版存在 applicants_upper)或「沒有上限」。
  // 舊卡只有頁面原文(「兩週內 6~10 人」)的算查不到:程式不從頁面的字裡挑數字(#774)
  function crowdOf(j){var n=[j.applicants_upper,j.applicants].filter(function(x){return typeof x==='number';})[0];
    return n!==undefined?n:j.applicants==='沒有上限'?Infinity:null;}
  function crowdOrd(j){var n=crowdOf(j); return n===null?9e9:Math.min(n,8e9);}   // 人少的排前面,沒有上限的排後面,沒資料的最後
  // 「最可能喜歡」:找缺那一輪判斷過的(對照他的原話給 1-5,j.src.fit)排前面;
  // 其餘照 j.like(職稱加摘要像他喜歡過的程度 − 像不喜歡過的程度,0-100,prefs.like_scores;
  // 拿他表過態的卡驗過 AUC 0.82)。
  function fitOf(j){return (j.src&&+j.src.fit)?100+(+j.src.fit):(+j.like||0);}
  // 「喜歡又有機會」:對味 × 錄取機會(都是找缺 agent 給的 1-5);沒有錄取機會的(升級前的卡)排後面,照最可能喜歡排
  function oddsOf(j){var s=j.src||{}; return +s.fit&&+s.odds?1000+s.fit*s.odds:fitOf(j);}
  // 找缺那一輪判斷的結果:對味幾分、怎麼找到的、根據他哪幾句(判斷時引用的是他的原話,理由照抄)。
  function srcLineHTML(j){var s=j.src; if(!s||!s.fit)return '';
    // 找法的名字(更深、更廣)是找新職缺那幾顆鈕的字:卡上同時寫它是怎麼找的,不用回去對按鈕
    return '<div class="srcline">'+ic('target')+' 對味 '+esc(s.fit)+'/5 · '+(+s.odds?'錄取機會 '+esc(s.odds)+'/5 · ':'')+(FIND_HOW[s.mode]?'用「'+esc(FIND_MODE[s.mode])+'」找到('+esc(FIND_HOW[s.mode])+')':esc(FIND_MODE[s.mode]||s.mode))+esc(s.direction?'「'+s.direction+'」':'')+
      (s.why?'<span class="srcwhy">'+esc(s.why)+'</span>':'')+'</div>';}
  // 找缺卡上 agent 交回的每一個值都是一筆紀錄 {claim, raw, state, marks}(tools/find.py _record;舊卡是單一的 mark)。
  // 程式一字不差核對過的照事實畫,其他一律標明是 agent 說的;卡上只有這幾支決定這件事。
  var CLAIM_LABEL={title:'職稱',company:'公司',posted_at:'刊登日期',applicants:'應徵人數',status:'招募狀態',
    fit:'為什麼適合你',co:'公司在做什麼',loc:'地點',salary:'薪資',deadline:'截止日',bar:'門檻',ammo:'彈藥'};
  function claimOf(j,key){var v=j.src&&j.src.verification||{};
    return (v.fields||{})[key]||(v.summary&&v.summary.fields||{})[key]||null;}
  function claimFact(r){return !!r&&r.state==='程式核對過';}
  // 沒核對到的值旁邊掛來源小標籤(#807 第 1 點,跟同步清單、填表卡同一套);核對過的當事實畫,不掛(不影響決定就不顯示)
  function claimSrc(r){var m=((r&&r.marks)||[]).filter(function(x){return x&&x.source;})[0]; return m?m.source:'agent 說的';}
  function claimTag(r){return claimFact(r)?'':'<span class="fact-unverified">'+srcTag(claimSrc(r))+'</span>';}
  function claimSaid(r){
    var marks=(r.marks||[r.mark]).filter(Boolean).map(function(m){return m.text;}).filter(Boolean);
    return claimFact(r)&&r.claim?[r.claim]:marks.length?marks:r.claim?['agent 說：'+r.claim]:[];}
  function claimBody(r,id){
    var fact=claimFact(r)&&r.claim?'<div>agent 說：'+esc(r.claim)+'</div>':'';
    var all=(r.marks||[r.mark]).filter(Boolean), agentWords=all.filter(function(m){return m.code==='AGENT_WORDS';})
      .map(function(m){return (m.params||{}).words||String(m.text||'').replace(/^agent 說：/,'');}).filter(Boolean).join('、');
    var hasBoth=all.some(function(m){return ['SAID_VS_ACTUAL','CLAIM_MISMATCH','FIELD_SIDE_BY_SIDE','ROW_FIELD_BAD'].indexOf(m.code)>=0;});
    var marks=all.filter(function(m){return m.code!=='AGENT_WORDS';})
      .map(function(m){return m.text||'';}).filter(Boolean);
    var entries=(fact?[fact]:[]).concat(marks.map(function(t){return '<div>'+esc(t)+'</div>';}));
    if(agentWords&&!hasBoth&&!fact)entries.push('<div>agent 說：'+esc(agentWords)+'</div>');
    if(!entries.length)entries.push(r.claim?'<div>agent 說：'+esc(r.claim)+'</div>':'<div>agent 沒交代</div>');
    // 頁面原文(agent 引、程式讀到的那一段)照舊附上;標記裡已經寫了的不重複
    if(r.raw&&!fact&&!marks.some(function(t){return t.indexOf(r.raw)>=0;}))entries.push('<div>程式讀到：'+esc(r.raw)+'</div>');
    return entries.join('')+(r.shot&&id?'<div>'+evLink(id,r.shot,r.shot_cropped?'這一格的截圖':'那一頁的截圖')+'</div>':'');}
  function claimsHTML(j){
    var s=j.src||{}, v=s.verification, out='';
    if(v){
      var keys=Object.keys(CLAIM_LABEL);
      var facts=v.state==='verified'&&keys.every(function(k){var r=claimOf(j,k);
        return !r||!r.claim||_EMPTY.test(String(r.claim).trim())||claimFact(r);});
      var st=claimOf(j,'status')||{};
      // 第一層只寫每種來源幾欄,每一欄的說明、原文、截圖收進「看證據」(#807 第 1 點)
      var cnt={}, order=[];
      var count=function(src){if(!(src in cnt)){cnt[src]=0; order.push(src);} cnt[src]++;};
      keys.forEach(function(k){var r=claimOf(j,k)||{}; if(!claimFact(r))count(claimSrc(r));});
      // 讀頁狀態、條件沒核對到(tools/web/listing.py fetched、find.py card_of)跟欄位同一個「看證據」
      var pageMarks=(v.marks||[]).filter(function(m){return m&&m.text;});
      if(!facts)pageMarks.forEach(function(m){count(m.source||'');});
      var noPageText=pageMarks.some(function(m){return m.code==='PAGE_NO_TEXT';});
      out+=facts?(st.claim?'<div class="srcwhy">🤖 頁面招募狀態：'+esc(st.claim)+(st.raw?' · 原文「'+esc(st.raw)+'」':'')+'</div>':''):
        '<div class="repost-note verification-note">'+fold('vev:'+j.id,'<strong>'+esc(v.label||'核對不了')+'</strong> '+
          order.map(function(k){return srcTag(k)+' '+cnt[k];}).join(' ')+' <span class="ev-open">看證據</span>',
        keys.map(function(k){var r=claimOf(j,k)||{};
          return '<div><strong>'+CLAIM_LABEL[k]+' '+(claimTag(r)||srcTag('程式核對過'))+'</strong>'+claimBody(r,j.id)+'</div>';}).join('')+
        ((v.page_status==='ok'||v.page_status==='partial')?
          fold('vpage:'+j.id,'程式讀取的頁面原文（前 1,200 字）','<pre>'+esc(v.page_excerpt||'')+'</pre>'):
          '<div>'+(noPageText?'那一頁讀不出字':'那一頁讀不到')+'</div>')+
        (v.missing?'<div>agent 說：'+esc(v.missing)+'</div>':'')+
        (v.report_issue&&v.report_issue.text?'<div>'+esc(v.report_issue.text)+
          (v.report_issue.code==='SHEET_BROKEN'&&(v.report_issue.params||{}).said?
            '<div>agent 說：'+esc(v.report_issue.params.said)+'</div>':'')+'</div>':'')+
        (v.page_file?'<a class="ap-shot" href="/api/evidence-file?c='+encodeURIComponent(j.id)+'&amp;r='+
          v.page_file.split('/').map(encodeURIComponent).join('&amp;f=')+'" target="_blank" rel="noopener">完整程式讀頁證據</a> ':'')+
        (v.screenshot_file?evLink(j.id,v.screenshot_file,'頁面截圖')+' ':'')+
        roundLink(j.id,s.rounds)+(v.screenshot_error?'<div>那一頁沒有截圖</div>':'')+pageMarks.map(function(m){return markHTML(m,j.id);}).join(''),{cls:'ev-fold'})+
        '</div>';
      if(facts)out+=marksFold('vmarks:'+j.id,pageMarks,'',j.id);   // 讀頁狀態、條件沒核對到(tools/web/listing.py fetched、find.py card_of)
    }
    // 貼進來的網址是列了好幾個職缺的總表:agent 看得懂、程式只照列,告訴他下一步(#710)
    if(s.not_single)out+='<div class="repost-note"><strong>agent 判斷：這一頁不是單一職缺</strong>'+(s.why?'<div>agent 說：'+esc(s.why)+'</div>':'')+
      '<div>打開原頁，把你要的那個職缺的網址貼進「加進新職缺」；這張可以標「不喜歡」或移除。</div></div>';
    var hint=s.repost_hint;   // 公司與職稱跟舊卡一字不差:程式只比字,是不是同一個缺他自己看
    if(hint&&hint.text)out+='<div class="repost-note"><strong>↻ '+esc(hint.text)+'</strong>'+(hint.cards||[]).map(function(id){
      var o=jobs.filter(function(x){return x.id===id;})[0]; return '<div>'+esc(o?o.target||id:id)+'</div>';}).join('')+'</div>';
    // 重貼、幽靈/詐騙都是 agent 的判斷:照樣進看板,附它引的那一段,讓他自己決定。
    var reposts=(s.reposts||[]).filter(function(r){return r&&(claimSaid(r).length||r.raw);});
    if(reposts.length)out+='<div class="repost-note"><strong>↻ agent 判斷：可能是重貼</strong>'+reposts.map(function(r){return claimBody(r,j.id);}).join('')+'</div>';
    var risk=s.risk;
    if(risk&&['ghost','scam'].indexOf(risk.kind)>=0)
      out+='<div class="repost-note"><strong>'+ic('ghost')+' agent 判斷：'+(risk.kind==='scam'?'可能是詐騙職缺':'可能是幽靈職缺')+'</strong>'+
        claimBody(Object.assign({claim:risk.why},risk),j.id)+'</div>';
    return out;
  }
  function sortJobs(l){
    var f={
      added:function(a,b){return (daysSince(a.added)==null?9e9:daysSince(a.added))-(daysSince(b.added)==null?9e9:daysSince(b.added));},
      posted:function(a,b){return (daysSince(a.posted_at)==null?9e9:daysSince(a.posted_at))-(daysSince(b.posted_at)==null?9e9:daysSince(b.posted_at));},
      oldest:function(a,b){var x=daysSince(a.posted_at),y=daysSince(b.posted_at);
        return (y==null?-1:y)-(x==null?-1:x);},   // 掛最久的先看:常設缺/沒人管的先攤出來
      few:function(a,b){var x=crowdOrd(a), y=crowdOrd(b); return x===y?f.posted(a,b):x-y;},   // 一樣多:剛上架的先
      co:function(a,b){return companyOf(a).localeCompare(companyOf(b));},
      fit:function(a,b){return fitOf(b)-fitOf(a);},
      odds:function(a,b){return oddsOf(b)-oddsOf(a);}
    };
    var cmp=f[sortBy];
    return cmp?l.slice().sort(cmp):l;
  }
  var filtersOpen=false;
  // 手機搜尋(Material 3 的 SearchView):按搜尋鈕打開獨立的一層,畫面只剩搜尋框、一行「在哪一頁搜到幾張」、結果;
  // 頁首那幾塊不逐塊判斷,整層不畫(board.css 的 body.sv)。字刪光層仍開著(搜尋框、焦點、鍵盤都在),只有返回鈕才關掉並回到原頁。
  // 搜哪些卡、在哪一頁搜,照 overviewBase 不變。
  // SVOPEN 是「要不要開」,SVON 是這一輪畫出來的樣子(renderApp 一處算,其他地方只讀 SVON),所以載入途中不會讀到還沒賦值的 STAGES、REVIEW
  var SVOPEN=false, SVON=false, SVY=0;
  function pageY(){return Math.round(window.pageYOffset||document.documentElement.scrollTop||0);}
  function isMob(){return window.matchMedia('(max-width:720px)').matches;}
  function svEligible(){return !REVIEW&&active!=='iv'&&active!=='rm'&&active!=='cfg'&&STAGES.indexOf(active)<0;}
  function searchViewNow(){return SVOPEN&&isMob()&&svEligible();}
  function svClose(){if(!SVOPEN)return; var was=SVON;
    SVOPEN=false; searchQuery=''; filtersOpen=false; if($('q'))$('q').value='';
    renderApp(); if(was)window.scrollTo(0,SVY);   // 回到打開搜尋那一刻的位置
    saveView(); if($('ftog'))$('ftog').focus({preventScroll:true});}   // 焦點回搜尋鈕但不讓頁面跳(不然捲動位置被鈕拉回頂端)
  // 搜尋層上「在新職缺搜「字」N 張 · 進板 30 天內」那一行(放在頁首、不隨結果重畫,讀屏才念得到張數變了)
  function svLine(txt,hasConds){var t=$('svtxt'), b=document.querySelector('[data-svclr]'); if(t)t.textContent=txt; if(b)b.hidden=!hasConds;}
  function _matchQ(j,q){var s=j.sum||{}; var hay=((j.target||'')+' '+companyOf(j)+' '+jobTitle(j)+' '+(j.note||'')+' '+(s.fit||'')+' '+(s.co||'')+' '+(s.bar||'')+' '+(s.ammo||'')).toLowerCase(); return hay.indexOf(q)>=0;}
  // 流程各階和已移除也照搜尋字篩卡片清單(同一套比對);標題寫明是搜尋結果、整頁共幾張
  function qHits(arr){return searchQuery?arr.filter(function(j){return _matchQ(j,searchQuery);}):arr;}
  function qHead(hits,arr){return '搜「'+esc(searchQuery)+'」 <span class="n">'+hits.length+' 張 · 共 '+arr.length+'</span> '+
    '<button class="rchip clr" type="button" data-qclr="1">清掉搜尋</button>';}
  function qNone(t){return '<p class="applyempty">「'+esc(t)+'」裡沒有含「'+esc(searchQuery)+'」的卡。</p>';}
  function esc(s){return String(s).replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/>/g,'&gt;').replace(/"/g,'&quot;');}   // 引號也跳脫:同一段字會被放進 title="…" 這類屬性
  function escA(s){return esc(s);}
  // 連結只收 http(s):職缺名稱、回音的連結都是 agent 從網頁讀來的,javascript: 之類的一點就在看板裡跑
  function safeUrl(u){u=String(u||'').trim(); return /^https?:\/\//i.test(u)?u:'#';}
  function inl(s){
    // 先整段跳脫再套 markdown:職缺名稱、彈藥、備註是 agent 從職缺頁讀來的,網頁裡夾的 <img onerror> 會在看板上執行
    s=escA(s);
    // 標題後面那串「（[現行頁](url)）」拿掉:整個標題本身就是連結(見 headHTML),
    // 可點範圍是一整行,比一個小圖示好按。這裡只負責把那串標籤去掉。
    s=s.replace(/（\[[^\]]*\]\((https?:\/\/[^)]+)\)）/g,'');
    s=s.replace(/\[([^\]]+)\]\((https?:\/\/[^)]+)\)/g,function(m,t,u){return '<a href="'+u+'" target="_blank" rel="noopener">'+t+'</a>';});
    s=s.replace(/\*\*([^*]+)\*\*/g,'<strong>$1</strong>'); return s;
  }
  function pill(ch){var c='ch-direct'; if(ch.indexOf('暖網')>=0)c='ch-warm'; else if(ch.indexOf('owner')>=0)c='ch-owner'; return c;}
  function sentOf(id){return (FB[id]&&FB[id].s)||'';}
  function removed(id){return !!(FB[id]&&FB[id].rm);}
  // 封鎖名單存在 FB.__block__(跟他的標記同一份檔,手機電腦同步、agent 也讀得到)
  if(!FB['__block__'])FB['__block__']=[];
  // 這張的公司在不在封鎖名單上、落在哪一條:後台算(下一步的 blocked;大小寫、特殊字元不同也算同一家)
  // 這張卡在哪一頁:分頁數字、分頁內容、跳過去、各頁張數都問它,不各寫一份條件。
  // 'rm' 已移除;流程四階;'' 公司封鎖了(哪一頁都不列;已投出的照留當紀錄);其餘照表態,沒表態是 'none'
  function placeOf(id){var f=FB[id]||{};
    if(f.rm)return 'rm'; if(nextOf(id).blocked&&f.app!=='sent')return '';
    return STAGES.indexOf(f.app)>=0?f.app:(f.s||'none');}
  // 分頁 t 列不列這張:它所在的那頁;找工作那幾頁的也在「全部」;已投出、面試中或拿到 offer 的也在「面試準備」
  function onTab(id,t){var p=placeOf(id), f=FB[id]||{};
    return p===t||(t==='all'&&!!p&&p!=='rm'&&STAGES.indexOf(p)<0)||(t==='iv'&&p==='sent'&&(f.oc==='iv'||f.oc==='offer'));}
  function onPage(t){return jobs.filter(function(j){return onTab(j.id,t);});}
  // 這家(公司列上的名字,或封鎖名單上的那一條)的卡:後台給的公司名一樣,或落在名單的這一條
  function coJobs(co){return jobs.filter(function(j){return companyOf(j)===co||nextOf(j.id).blocked===co;});}
  // 「這家全部進準備區」會動到哪幾張:還沒進管線、也沒被移除的才算。
  // 已經在準備區/待你決定/可投遞/已投遞的一律不動——把投出去的拉回準備區是破壞,不是方便。
  function coPrepList(cc){
    return cc.filter(function(j){var f=FB[j.id]||{}; return !f.app&&!removed(j.id);});
  }
  function coPrepN(cc){return coPrepList(cc).length;}
  // 只搬這一列畫面上數到的那幾張(LAZY 存的就是這一列、這一頁、篩過的卡)。以前按下去重掃這家「全部」:
  // 👎、😐、出錯了、被篩掉的也一起搬進去,按鈕上寫 1 張、實際搬了 5 張。
  function coPrepAll(key){
    var cc=LAZY[key]||[], co=cc.length?companyOf(cc[0]):'';
    var todo=coPrepList(cc);
    if(!todo.length){snack('「'+co+'」這裡沒有可以送的缺(都已經在流程裡了)'); return;}
    pressAll(todo.map(function(j){delete justMarked[j.id]; return [j.id,null,{app:'prep'}];}),
      function(n){return '已把「'+co+'」的 '+n+' 個缺送去「準備履歷」';});
  }
  // 公司選單「這家全部移除」:只動這一列畫面上的那幾張(跟「全部送去準備履歷」同一個範圍),可以復原
  // 已投出的單張本來就不給移除(投都投了,留著當紀錄),整家移除也不收它們
  function coRmList(cc){return cc.filter(function(j){return !removed(j.id)&&(FB[j.id]||{}).app!=='sent';});}
  // 一次移除好幾張:agent 正在做、送出結果不明的那幾張不動(狀態表修正 11、14);其他的確認送出一起作廢。後台收了才算
  function rmMany(ids,val,msg){
    return pressAll(ids.filter(function(id){return !dsBusyWhy(id);}).map(function(id){delete justMarked[id];
      return [id,(FB[id]||{}).app==='ship'?{ev:'leave'}:null,{rm:val}];}),function(n){return n?msg(n):'';});}
  function coRmAll(key){
    var cc=LAZY[key]||[], co=cc.length?companyOf(cc[0]):'';
    rmMany(coRmList(cc).map(function(j){return j.id;}),1,function(n){return '已把「'+co+'」的 '+n+' 個缺移到「已移除」';});
  }
  // 已移除那一頁的「這家全部放回」:這一列畫面上的那幾張回到原本的分頁
  function coBackAll(key){
    var cc=LAZY[key]||[], co=cc.length?companyOf(cc[0]):'';
    pressAll(cc.map(function(j){return [j.id,null,{rm:null}];}),function(n){return '已把「'+co+'」的 '+n+' 張放回看板(回到原本的分頁)';});
  }
  // 封鎖、解除封鎖一家。解除時拿掉名單上落到這家的每一條(後台說這家的卡落在哪一條)
  function toggleBlock(co){
    if(!Array.isArray(FB['__block__']))FB['__block__']=[];
    var cc=coJobs(co), hits=[co].concat(cc.map(function(j){return nextOf(j.id).blocked;}).filter(Boolean));
    var l=FB['__block__'], blocking=!l.some(function(x){return hits.indexOf(x)>=0;});
    // 這家有卡 agent 正在做、或送出結果不明:先擋下(狀態表修正 11、14)
    var busy=blocking&&cc.filter(function(j){return dsBusyWhy(j.id);})[0];
    if(busy){snack('「'+cardName(busy)+'」'+dsBusyWhy(busy.id)); return;}
    FB['__block__']=blocking?l.concat([co]):l.filter(function(x){return hits.indexOf(x)<0;});
    // 封鎖了就不會再投這家:流程裡還沒投出的卡一起退出(確認送出一起作廢),不然看不見的卡還在背景被準備、被填表。
    var outs=blocking?cc.filter(function(j){var f=FB[j.id]; return f&&['prep','ready','ship'].indexOf(f.app)>=0;}):[];
    commit(['__block__']).then(function(slips){
      pressAll(outs.map(function(j){return [j.id,FB[j.id].app==='ship'?{ev:'leave'}:null,{app:null}];}),function(n){
        return blocking?('已封鎖「'+co+'」,找缺也不會再挖'+(n?';流程裡的 '+n+' 張一起退出':'')):('已解除封鎖「'+co+'」');},slips);});
  }
  var NEW_DAYS=7;
  function daysSince(d){
    if(!d)return null;
    var t=Date.parse(d+'T00:00:00'); if(isNaN(t))return null;
    return Math.floor((Date.now()-t)/86400000);
  }
  function isNew(j){var n=daysSince(j.added); return n!==null&&n<=NEW_DAYS;}
  // 這個缺在站台上開多久了(刊登日由 find 保存 agent 引用的頁面原文與日期)。
  // 開太久常常是長期掛著的常設缺,值得他一眼看到。
  function openedBadge(j){
    var n=daysSince(j.posted_at);
    if(n===null)return '';
    var cls=n>riskDays()?'opened old':'opened';
    // 橘點的意思直接寫出來(手機沒有滑鼠提示):開超過半年的常是長期掛著的常設缺
    return '<span class="'+cls+'" title="'+esc(j.posted_at)+' 上架（'+esc(j.posted_src||'')+'）">開了 '+n+' 天'+(n>riskDays()?' · 超過 '+riskDays()+' 天':'')+'</span>';
  }
  // 職缺頁公開的應徵人數;人數天天在變,滑過去看是哪天抓的
  function crowdBadge(j){
    var top=crowdOf(j); if(top===null&&!j.applicants)return '';
    var said=function(n){return typeof n==='number'?n+' 人':n;};
    var shown=top===null?said(j.applicants)+'應徵':top===Infinity?'應徵人數沒有上限':'最多 '+top+' 人應徵';
    var log=(j.applicants_log||[]).filter(function(x){return x&&x[1]!=null&&x[1]!=='';});
    var tip=log.length>1?log.map(function(x){return (x[0]||'?')+' '+said(x[1]);}).join(' → ')
      :'職缺頁上的應徵人數('+(j.applicants_at||'')+' 抓)';
    return '<span class="opened" title="'+esc(tip)+'">'+esc(shown)+
      (log.length>1?'(原 '+esc(said(log[0][1]))+')':'')+'</span>';
  }
  // 找缺時設了條件、但職缺頁沒寫的那幾項(例如薪資面議):留著讓他自己看,卡上講清楚
  function termsBadge(j){
    var u=j.terms_unknown||[]; if(!u.length)return '';
    return '<span class="opened" title="找這張時設了這幾項條件,但職缺頁上沒寫,沒辦法比">'+esc(u.join('、'))+'查不到</span>';
  }
  // 104 顯示「企業最後處理履歷時間」、Indeed 自動標 Response seems unlikely。我們沒有雇主端資料,
  // 但手上三個訊號合起來能講同一件事:掛超過半年、死線已過、連結檢查沒過。
  // 死線那一天整天都還來得及:後台認出是哪一天(card.deadline → j.dl),這裡比當地的今天。以前用 Date.parse('2026-09-27')
  // 是 UTC 零點,台灣早上 8 點就顯示「死線已過」
  function deadlinePassed(j){return !!j.dl&&today()>j.dl;}
  function riskBadge(j){
    var r=[];
    if(postedTooLong(j))r.push('掛超過 '+riskDays()+' 天');
    if(deadlinePassed(j))r.push('死線已過');
    // 連結失效在標題旁已經有一顆「原頁失效(本卡內容已留存)」,這裡不再重複講

    if(!r.length)return '';
    return '<span class="risk" title="'+esc(r.join('、'))+':雇主可能早就沒在看這個缺">'+ic('triangle-alert')+' '+esc(r[0])+(r.length>1?' +'+(r.length-1):'')+'</span>';
  }
  // 進板兩週還沒表態的:已經在投遞流程裡的卡不算(它不用再表態)
  function isStale(j){var n=daysSince(j.added); return n!==null&&n>14&&!sentOf(j.id)&&STAGES.indexOf((FB[j.id]||{}).app)<0;}
  function addedText(j){var n=daysSince(j.added); return n===null?'進板日期不明':n<=0?'今天進板':(n===1?'昨天進板':n+' 天前進板');}
  function addedBadge(j){
    var n=daysSince(j.added);
    if(n===null)return '<span class="added" title="不知道什麼時候進板的">進板日期不明</span>';
    var txt=addedText(j);
    var cls=n<=NEW_DAYS?' fresh':(isStale(j)?' stale':'');
    return '<span class="added'+cls+'" title="'+esc(j.added)+' 進板'+(cls===' stale'?'(放兩週還沒表態)':'')+'">'+txt+(cls===' stale'?' · 放兩週還沒表態':'')+'</span>';
  }
  // 公司列的開合跟其他開合一樣記在 FOLD(key = 'co:'+coKey),重整就全部收起來。
  function coKey(cat,co){return cat+'|'+co;}
  $('hdr').innerHTML=$('t-hdr').innerHTML;
  $('hdr').querySelector('.brand').innerHTML=LOGO;
  // 桌機的外觀切換放在頁首右邊(手機收在「全部分頁」清單最底下)
  // 很少用到:收成一顆圖示鈕,點開才是三選一(以前三格有框的分段鈕放在頁首最顯眼的地方,比搜尋還重)
  (function(){var sb=$('savebar'); if(sb)sb.insertAdjacentHTML('afterend','<span class="theme-w"><button type="button" class="tool-b" data-themeopen="1" aria-expanded="false" aria-label="外觀" title="外觀">'+
    ic('palette')+'</button><span class="theme-pop" hidden>'+themeSegHTML()+'</span></span>');})();
  function themePop(open){var b=document.querySelector('#hdr [data-themeopen]'), p=document.querySelector('#hdr .theme-pop'); if(!b||!p)return;
    p.hidden=!open; b.setAttribute('aria-expanded',String(open)); b.classList.toggle('on',open);}
  document.addEventListener('click',function(e){var b=e.target.closest&&e.target.closest('[data-themeopen]');
    if(b){themePop(b.getAttribute('aria-expanded')!=='true'); return;}
    if(!(e.target.closest&&e.target.closest('#hdr .theme-pop')))themePop(false);});
  document.addEventListener('keydown',function(e){if(e.key==='Escape')themePop(false);});
  function renderFacetInd(){if(typeof applyFilterUI==='function')applyFilterUI(); var el=$('facetf'); if(!el)return; el.innerHTML=activeFacet?('<span class="ff">篩選:'+esc(activeFacet)+' <b>'+ic('x')+'</b></span>'):'';}
  // 頁首這兩顆是一排並列的開關(底下的框是整排寬),不能做成 <details>:是按鈕,不帶摺疊箭頭,
  // 打開時整顆變色(.on)、aria-expanded 跟著改,預設關,只在這次瀏覽期間記著。
  function applyFilterUI(){var fb=$('filterbox'); if(fb)fb.style.display=(filtersOpen||SVON)?'flex':'none';
    var on=(active==='iv')?ivQuery:(activeFacet||searchQuery);
    var b=$('ftog'); if(b){b.classList.toggle('on',filtersOpen||!!on); b.setAttribute('aria-expanded',filtersOpen?'true':'false');}
    var st=$('ftogst'); if(st){st.textContent=(on&&!filtersOpen?'●':'');}}
  if($('ftog')){$('ftog').addEventListener('click',function(){
    if(isMob()&&svEligible()){SVOPEN=true; renderApp(); if($('q'))$('q').focus(); return;}   // 手機:開搜尋層
    filtersOpen=!filtersOpen; applyFilterUI(); renderApp(); if(filtersOpen&&$('q'))$('q').focus();});}
  applyFilterUI();
  if($('hdr'))$('hdr').addEventListener('click',function(e){
    if(e.target.closest('[data-svback]')){svClose(); return;}
    if(e.target.closest('[data-svclr]')){clearAllConds(true); $('q').focus();}});   // 鈕清完會藏起來,焦點還給搜尋框,鍵盤才不會收
  window.matchMedia('(max-width:720px)').addEventListener('change',function(){if(searchQuery||SVOPEN)renderApp();});   // 轉橫、拉寬到桌機版面:搜尋層跟著收;窄回來接回搜尋層(renderApp 開頭那條規則)
  if($('q')){$('q').addEventListener('input',function(e){var v=(e.target.value||'').trim().toLowerCase();
    if(active==='iv'){ivQuery=v;renderApp();applyFilterUI();return;}   // 面試準備那頁:只搜題庫
    searchQuery=v;userFiltered=true;renderApp();saveView();});}
  if($('facetf')){$('facetf').addEventListener('click',function(){activeFacet='';renderFacetInd();renderApp();});}
  if(FB['__scratch__']&&!FB['__notes__']){FB['__notes__']=[{id:'n0',t:FB['__scratch__']}];delete FB['__scratch__'];}
  if(!Array.isArray(FB['__notes__']))FB['__notes__']=[];
  // textarea 跟著內容長高:以前固定兩行,他寫的想法會被切掉一半看不到。
  // 收合中的公司量不到高度(scrollHeight=0),量到 0 就別寫,不然展開後會是一條縫。
  function autogrow(ta){if(!ta||ta.offsetParent===null)return;ta.style.height='auto';
    var h=ta.scrollHeight; if(!h)return; ta.style.height=Math.max(h+2,38)+'px';}
  // 先全部改、再全部量、最後一起寫:一格一格來的話每一格都逼瀏覽器重排整頁,幾百張卡會讓畫面停住好幾秒(#722)
  function autogrowAll(root){
    var all=[].filter.call((root||document).querySelectorAll('.note-t,.fb-t,.rz-fb,.ans-ta'),function(ta){return ta.offsetParent!==null;});
    all.forEach(function(ta){ta.style.height='auto';});
    all.map(function(ta){return ta.scrollHeight;}).forEach(function(h,i){if(h)all[i].style.height=Math.max(h+2,38)+'px';});}
  var notesOpen=false;
  function noteCount(){return (FB['__notes__']||[]).filter(function(x){return (x.t||'').trim();}).length;}
  function applyNotesUI(){var w=$('noteswrap'); if(w)w.style.display=notesOpen?'':'none';
    var b=$('ntog'); if(b){b.classList.toggle('on',notesOpen); b.setAttribute('aria-expanded',notesOpen?'true':'false');}
    var st=$('ntogst'); if(st){var n=noteCount(); st.textContent=((n&&!notesOpen)?String(n):'');}
    if(notesOpen)autogrowAll($('noteswrap'));}
  // 照建立先後排(id 是 n + 建立時間):後台的清單是一條一條認的,刪掉又復原的那則存回去會排到最後,畫面不跟著跑
  function noteNo(n){var m=/^n(\d+)$/.exec(n.id||''); return m?+m[1]:Infinity;}
  function renderNotes(){var box=$('notes'); if(!box)return; FB['__notes__'].sort(function(a,b){var x=noteNo(a), y=noteNo(b); return x===y?0:x<y?-1:1;}); box.innerHTML=FB['__notes__'].map(function(n){return '<div class="note-card" data-nid="'+n.id+'"><textarea class="note-t" rows="2" placeholder="記個想法…">'+esc(n.t||'')+'</textarea><div class="note-actions"><button class="note-save" type="button">儲存</button><button class="note-del" type="button">刪除</button></div></div>';}).join(''); autogrowAll(box); applyNotesUI();}
  // 「我的想法」是打字:跟卡片上的心得一樣,停 2 秒或離開輸入框才存,也不在每個鍵重寫整份標記
  function markNotesDirty(){dirty['__notes__']=true; if(typeof refreshBar==='function')refreshBar(); scheduleSave(2000);}
  if($('ntog')){$('ntog').addEventListener('click',function(){notesOpen=!notesOpen; applyNotesUI(); if(notesOpen){var t=$('noteswrap').querySelector('.note-t'); if(t)t.focus();}});}
  // ---- PR 預覽(#809,tools/pr_preview.py):每個 PR 另開一個看板,跑那個 PR 的程式和真實資料的副本 ----
  // 預覽看板自己:上方寫著是哪個 PR,免得跟正式看板搞混(只有包含這段的分支會顯示)
  (function(){var p=(D.cfg||{}).preview_of; if(!p||!document.body)return;
    var bar=document.createElement('div'); bar.className='prv-banner';
    bar.innerHTML='預覽 PR #'+esc(p.number)+':'+esc(p.title||'')+' · 這是真實資料的副本,在這裡改的不會寫回正式看板 · <a href="'+escA(p.url||'')+'" target="_blank" rel="noopener">PR 頁面</a>';
    document.body.insertBefore(bar,document.body.firstChild);})();
  // 正式看板:在背景問一次;這台電腦登入的 GitHub 帳號能推送開發 repo 才出現「PR 預覽」,其他人什麼都看不到
  (function(){if(!(D.cfg||{}).pr_previews)return;
    var open=false, prs=[], timer=null, wins={};   // wins:按「開預覽」當下先開好的分頁,好了再導過去(之後才開會被瀏覽器擋)
    function url(port){return location.protocol+'//'+location.hostname+':'+port+'/';}
    function act(x){var v=x.preview||{};
      if(v.state==='ready')return '<a class="prv-go" href="'+escA(url(v.port))+'" target="_blank" rel="noopener">打開預覽</a><button type="button" data-prv="close" data-n="'+x.number+'">關掉</button>'+(v.sha&&v.sha!==x.sha?'<button type="button" data-prv="open" data-n="'+x.number+'">換成最新推送</button>':'');
      if(v.state==='preparing')return '<span class="prv-m">'+esc(v.msg||'準備中…')+'</span>';
      return '<button type="button" data-prv="open" data-n="'+x.number+'">'+(v.state==='failed'?'再試一次':'開預覽')+'</button>'+(v.state==='failed'?'<span class="prv-m prv-bad">'+esc(v.msg||'')+'</span>':'');}
    function render(){var box=$('prvlist'); if(!box)return;
      box.innerHTML=prs.length?prs.map(function(x){return '<div class="prv-row"><div class="prv-h"><b>#'+x.number+'</b> '+esc(x.title)+' <span class="prv-br">'+esc(x.branch)+' · '+esc(new Date(x.updated).toLocaleString())+'</span></div>'+
        (x.summary?'<div class="prv-s">'+esc(x.summary)+'</div>':'')+
        '<div class="prv-a">'+act(x)+'<a href="'+escA(x.url)+'" target="_blank" rel="noopener">PR 頁面</a><a href="'+escA(x.diff)+'" target="_blank" rel="noopener">跟 main 的差別</a></div></div>';}).join(''):'<div class="prv-s">現在沒有開著的 PR。</div>';
      var st=$('ptogst'); if(st)st.textContent=(prs.length&&!open)?String(prs.length):'';
      prs.forEach(function(x){var v=x.preview||{}, w=wins[x.number]; if(!w||v.state==='preparing')return;
        if(v.state==='ready'&&!w.closed)w.location=url(v.port); else if(!w.closed)w.close();
        delete wins[x.number];});
      var busy=prs.some(function(x){return (x.preview||{}).state==='preparing';});
      clearTimeout(timer); if(busy)timer=setTimeout(poll,2000);}
    function poll(){fetch('/api/pr-previews?status=1').then(function(r){return r.json();}).then(function(j){if(!j.ok)return;
      prs.forEach(function(x){x.preview=j.states[String(x.number)]||{state:'off'};}); render();}).catch(function(){timer=setTimeout(poll,4000);});}
    // 回 false = 這個看板沒有 PR 預覽(404);其他錯誤照樣出現入口,面板裡寫原因
    function load(){return fetch('/api/pr-previews').then(function(r){return r.json().then(function(j){
      if(r.status===404)return false;
      if(!j.ok){prs=[]; render(); var box=$('prvlist'); if(box)box.innerHTML='<div class="prv-s prv-bad">'+esc(j.msg||'讀不到 PR 清單')+'</div>'; return true;}
      prs=j.prs; render(); return true;});}).catch(function(){return false;});}
    load().then(function(ok){if(!ok)return;
      var row=document.querySelector('.toolrow'), wrap=$('noteswrap'); if(!row||!wrap)return;
      var b=document.createElement('button'); b.type='button'; b.id='ptog'; b.className='tool-b'; b.setAttribute('aria-expanded','false');
      b.innerHTML='<span>PR 預覽</span><span class="st" id="ptogst"></span>'; row.appendChild(b);
      var w=document.createElement('div'); w.className='notes-wrap'; w.id='prvwrap'; w.style.display='none';
      w.innerHTML='<div class="scratch-lbl">開著的 PR。開預覽會另開一個看板,跑那個 PR 最新推上去的程式和一份真實資料的副本;在預覽裡改的不會寫回這裡,填表、同步、找缺不做真的事。</div><div id="prvlist"></div>';
      wrap.parentNode.insertBefore(w,wrap.nextSibling); render();
      b.addEventListener('click',function(){open=!open; w.style.display=open?'':'none'; b.classList.toggle('on',open); b.setAttribute('aria-expanded',open?'true':'false'); if(open)load(); else render();});
      w.addEventListener('click',function(e){var t=e.target.closest('[data-prv]'); if(!t)return; var n=+t.getAttribute('data-n'), op=t.getAttribute('data-prv');
        var x=prs.filter(function(y){return y.number===n;})[0]; if(x)x.preview={state:op==='open'?'preparing':'off',msg:op==='open'?'準備中…':''};
        if(op==='open'){var w=window.open('','_blank'); if(w){w.document.title='PR #'+n+' 預覽'; w.document.body.textContent='準備 PR #'+n+' 的預覽中…'; wins[n]=w;}}
        render();
        fetch('/api/pr-previews',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({op:op,number:n})}).then(function(r){return r.json();}).then(function(j){
          x=prs.filter(function(y){return y.number===n;})[0];   // 清單可能在這段時間重抓過,改新的那筆
          if(x)x.preview=j.ok?{state:j.state,port:j.port,sha:j.sha,msg:j.msg}:{state:'failed',msg:j.msg}; render();});});});})();
  var _nb=$('notes');
  if(_nb){ _nb.addEventListener('input',function(e){var ta=e.target.closest('.note-t'); if(!ta)return; autogrow(ta); var id=ta.closest('.note-card').getAttribute('data-nid'); var n=FB['__notes__'].filter(function(x){return x.id===id;})[0]; if(n){n.t=ta.value; markNotesDirty();}});
    _nb.addEventListener('click',function(e){ if(e.target.closest('.note-save')){doSave();return;} var d=e.target.closest('.note-del'); if(d){var id=d.closest('.note-card').getAttribute('data-nid'), L=FB['__notes__'], i=L.findIndex(function(x){return x.id===id;}); if(i<0)return;
      var gone=L.splice(i,1)[0]; renderNotes(); markNotesDirty();
      // 一按就沒、手機上又緊鄰「儲存」:跟移除卡片一樣給復原;放回去照建立先後排,回到原來的位置
      snack('刪掉這則想法',function(){FB['__notes__'].push(gone); renderNotes(); markNotesDirty();});}}); }
  var _na=$('note-add'); if(_na)_na.addEventListener('click',function(){FB['__notes__'].push({id:'n'+Math.max(Date.now(),1+Math.max.apply(null,FB['__notes__'].map(noteNo).filter(isFinite).concat(0))),t:''}); renderNotes(); markNotesDirty(); var ts=$('notes').querySelectorAll('.note-t'); if(ts.length)ts[ts.length-1].focus();});
  renderNotes();

  // ---- 履歷 × 語言:設定(「⚙ 設定」頁)定義可用履歷,agent 先判,使用者最終決定 ----
  var inApplyView=false;
  function resumeName(resumeId){for(var i=0;i<RESUMES.length;i++)if(RESUMES[i].id===resumeId)return RESUMES[i].name||resumeId;return resumeId||'?';}
  // 語言名稱用那個語言自己的寫法(Intl.DisplayNames);常見的三種照原本的字。
  function langLabel(l){var t={zh:'中文',en:'English',ja:'日本語'}[l]; if(t)return t;
    try{return new Intl.DisplayNames([l],{type:'language'}).of(l)||l;}catch(e){return l;}}
  function shipOf(j){return (j&&SHIP[j.id])||null;}
  // 這張用哪一份履歷、哪個語言:照後台算的(規則在 tools/ship.py 的 pick,看板沒有自己的一套)。
  // 選不出來(你指定的被取消勾選、還沒挑)回 null,原因在 shipOf(j).problem
  function pickOf(j){var r=shipOf(j); return r&&r.resume_id?{variant:r.resume_id,lang:r.lang}:null;}
  // 客製紀錄每份檔、每個語言各一筆(key <種類>:<id>:<語言>,跟 tools/ship.py 的 item_key 同一種)
  function custKey(kind,id,lang){return kind+':'+id+':'+lang;}
  // 已收下的客製版,原始檔後來換過了(後台比對簽章):不會寄出去,寄的是新的原始檔
  function custStale(j,key){var r=shipOf(j); return !!(r&&(r.stale_ids||[]).indexOf(key)>=0);}
  // 這張卡這份檔現在預覽、寄的是哪一份(客製版或原始檔):後台說的
  function cardFile(j,kind,id,lang){
    var r=shipOf(j), key=custKey(kind,id,lang), x=null;
    ((r&&r.files)||[]).forEach(function(f){if(f.id===key)x=f;});
    if(!x)return null;
    if(x.custom)return {kind:'custom',url:'/api/file?path='+encodeURIComponent(x.path),path:x.path};
    var url=x.preview?'/api/source-preview?kind='+encodeURIComponent(kind)+'&id='+encodeURIComponent(id)+'&lang='+encodeURIComponent(lang):'';
    return {kind:'source',url:url,preview:!!x.preview};
  }
  function cardAttachments(j){
    var r=shipOf(j);
    return ((r&&r.files)||[]).filter(function(f){return f.kind==='attachment';}).map(function(f){
      var doc=cardFile(j,'attachment',f.item,r.lang), item={name:f.name||f.item,short:f.short||'',slug:f.item};
      if(doc&&doc.url)item.preview=doc.url;
      return item;
    });
  }
  // 按了版本、語言(還沒存)或收下客製版之後,當下問後台這一張;回來之前又按了別的,舊的那個回覆丟掉
  var SHIP_ASK={};
  function askShip(id){
    var f=FB[id]||{}, n=SHIP_ASK[id]=(SHIP_ASK[id]||0)+1;
    return fetch('/api/ship-files?u='+encodeURIComponent(id)+'&resume_id='+encodeURIComponent(f.resume_id||'')+
                 '&lang='+encodeURIComponent(f.lang||''))
      .then(function(r){if(!r.ok)throw new Error('http '+r.status); return r.json();})
      .then(function(d){if(SHIP_ASK[id]!==n)return; SHIP[id]=d; renderAll(id);})
      .catch(function(){if(SHIP_ASK[id]===n)snack('要寄的檔案沒更新到,等一下會自己再對一次');});
  }
  // 設定改了、別的裝置改了標記、背景重建完:整批重拿。他手上還沒存的那幾張照他按的再問一次
  function takeShip(all){if(!all)return; SHIP=all; Object.keys(dirty).forEach(function(k){if(SHIP[k])askShip(k);});}
  function refreshShip(){
    return fetch('/api/ship-files').then(function(r){if(!r.ok)throw new Error('http '+r.status); return r.json();})
      .then(function(d){takeShip(d); renderAll(); return true;}).catch(function(){return false;});
  }
  // 設定裡沒寫短名稱時,附件用的是完整檔名(「王小明_某某分析報告.pdf」),一個 pill 在卡上佔三行。
  // 畫面上自己收:去掉副檔名、去掉開頭「人名_」那一段;完整名稱放在 title。
  function attShort(x){if(x&&x.short)return x.short;
    var n=String((x&&(x.name||x.slug))||x||'').replace(/\.(pdf|docx?|png|jpe?g)$/i,''), i=n.indexOf('_');
    return (i>0&&i<24&&n.length-i>6)?n.slice(i+1):n;}
  function attFull(x){return (x&&x.name)||(x&&x.slug)||x;}
  // 不標號碼:排的順序就是對方收到檔案的順序。
  function attPills(atts){return (atts||[]).map(function(x){
    var title=esc(attFull(x)),label=esc(attShort(x)),preview=x&&typeof x==='object'&&x.preview;
    // 一份一行、整行寬,檔名最多兩行:以前塞成右邊一欄短籤,五份全被截成「一份很長的作品說明…」
    var body=ic('file-text')+'<span class="att-n">'+label+'</span>';
    return preview?'<a class="att-pill att-preview" data-srcpv="'+escA(preview)+'" href="'+escA(preview)+'" title="預覽 '+title+'">'+body+'</a>':
      '<span class="att-pill" title="'+title+'">'+body+'</span>';}).join('');}
  // 兩個決定(版本、語言)agent 先判,使用者最終決定。長相要一樣、要相鄰,而且中間不要塞
  // 任何說明:agent 判了什麼、憑什麼判,全部收進下面那條摺疊行。
  // 履歷、語言兩排選鈕(選不出履歷時都不亮)。有流程的卡、還沒進流程的卡(展開「我已在外部送出」)共用
  function picksHTML(j,r,p){
    return '<div class="vd-row vd-picks"><span class="vd-pick"><span class="vd-lb">履歷</span><span class="vd-seg">'+(r.choices||[]).map(function(v){
        return '<button class="vd-b'+(p&&p.variant===v.id?' on':'')+'" data-vd="'+esc(j.id)+'" data-vv="'+esc(v.id)+'" type="button">'+esc(v.name||v.id)+'</button>';}).join('')+
      '</span></span><span class="vd-pick"><span class="vd-lb">語言</span><span class="vd-seg">'+(r.langs||LANGS).map(function(l){
        return '<button class="vd-b lg'+(p&&p.lang===l?' on':'')+'" data-lg="'+esc(j.id)+'" data-lv="'+esc(l)+'" type="button">'+langLabel(l)+'</button>';}).join('')+
      '</span></span></div>';
  }
  function verdictBlockHTML(j){
    var rz=j.resume;
    var contentHint=rz&&rz.content_problem?'<div class="stage-blocked">'+ic('triangle-alert')+' agent 判斷這是履歷內容問題;要改內容請開客製</div>':'';
    if(!inApplyView){
      if(!rz||!rz.recommend)return contentHint;
      var ch=!!((FB[j.id]||{}).variant||(FB[j.id]||{}).lang);
      return '<div class="vdmini y">'+ic('file-text')+' '+esc(AGENT)+' 判：'+esc(resumeName(rz.recommend))+
             ' · '+langLabel(rz.lang||LANGS[0])+(ch?'<b>· 你改過</b>':'')+'</div>'+
             (rz.pick_why?'<div class="vdmini-why">挑選理由：'+esc(rz.pick_why)+'</div>':'')+contentHint;
    }
    var r=shipOf(j); if(!r)return '<div class="vd vd-none">這張卡的要寄的檔案還沒算好,等一下會自己出來</div>'+contentHint;
    var p=pickOf(j);
    // 履歷、語言兩個切換排在同一列(窄螢幕放不下才換行):以前各佔一列,再加一列 Agent 判的,手機上光這塊就 300px。
    // 能選哪幾份、哪幾個語言照後台現在的設定(設定頁改了不用重新整理);選不出履歷時兩排都不亮
    // 準備履歷還沒產履歷:還沒挑是正常的「還沒開始」,不是警告(準備履歷時 agent 會挑)。
    // 這時兩排選鈕都不亮,攤開來像是要他一張一張挑:收進「要自己指定」,要指定才打開
    var _wait=!rzBuilt(j)&&(FB[j.id]||{}).app==='prep', pk=picksHTML(j,r,p);
    var h='<div class="vd'+(rz&&rz.recommend?' y':'')+'">'+(!p&&_wait?'':pk);
    if(r.lang_from)h+='<div class="vd-problem">'+ic('triangle-alert')+' 「'+esc(langLabel(r.lang_from))+'」不在你的語言清單上,改用 '+esc(langLabel(r.lang))+'</div>';
    // 什麼時候會開始只在這一頁最上面講一次(要按「準備履歷」還是自動準備會接),卡上只講這張的狀態
    if(!p)return h+'<div class="vd-problem'+(_wait?' wait':'')+'">'+ic(_wait?'hourglass':'triangle-alert')+' '+esc(r.problem||'還沒挑履歷')+
      (_wait?(PREP.running?'(正在準備履歷,'+esc(AGENT)+' 會挑)':autoDo(j.id)==='prep'?'('+esc(nextOf(j.id).auto.line)+')':' · 等產履歷,準備履歷時 '+esc(AGENT)+' 會挑'):'')+'</div>'+
      (_wait?fold('vdpick:'+j.id,'要自己指定履歷和語言',pk,{cls:'vdpick'}):'')+contentHint+'</div>';
    var vkey=p.lang+'-'+p.variant;
    var pv=(rz&&rz.variants&&rz.variants[vkey])||{}, file=cardFile(j,'resume',p.variant,p.lang);
    var hasBuilt=!file&&!!(pv.html||pv.html_lazy||(pv.pages&&pv.pages.length)||pv.pages_n||
                           (rz&&(rz.html||rz.html_lazy||(rz.pages&&rz.pages.length)||rz.pages_n)));
    var hasPreview=!!(file&&(file.kind==='custom'||file.preview))||hasBuilt;
    // 履歷來源預覽由來源追蹤更新;卡片保留 agent 對選擇的說明。
    if(rz&&rz.variants){
      if(pv.motive&&pv.motive.txt){
        h+='<div class="vd-mot">'+(pv.motive.lbl?'<span class="vm-k">'+esc(pv.motive.lbl)+'</span>':'')+
           '<span class="vm-t">'+esc(pv.motive.txt)+'</span></div>';
      }
    }
    h+='<div class="vd-ship">'+
       (hasPreview?'<button class="rz-open ship-rz" type="button" data-rz="'+esc(j.id)+'" data-var="'+esc(vkey)+'" data-rzkind="'+esc(file?file.kind:'built')+'">'+ic('file-text')+' '+langLabel(p.lang)+'·'+esc(r.resume_name||resumeName(p.variant))+'</button>':
         '<span class="ship-rz-missing">'+(file?'這份檔案沒有 PDF 預覽':'這份履歷尚未上傳')+'</span>')+
       '<span class="ship-att"><span class="ship-att-k">'+ic('paperclip')+' 附件 '+cardAttachments(j).length+' 份</span>'+attPills(cardAttachments(j))+'</span></div>';
    if(rz&&rz.recommend){
      // agent 原本判什麼,要看得到、不用點開:寫在「憑什麼」那一行的標題上,不另佔一列。
      var aLang=rz.lang||LANGS[0], vSame=(rz.recommend===p.variant), lgSame=(aLang===p.lang);
      h+=fold('vwhy:'+j.id,'<span class="vd-agent">'+ic('bot')+' '+esc(AGENT)+' 判 '+
         '<b class="'+(vSame?'':'ch')+'">'+esc(resumeName(rz.recommend))+'</b>'+
         '<b class="'+(lgSame?'':'ch')+'">'+langLabel(aLang)+'</b>'+
         ((!vSame||!lgSame)?'<i class="ch">你改過</i>':'')+'<span class="vd-why">憑什麼</span></span>',
         '<div class="vd-f"><span class="vd-k">版本</span><span>'+esc(rz.pick_why||'(沒寫)')+'</span></div>'+
         '<div class="vd-f"><span class="vd-k">語言</span><span>JD 原文是'+langLabel(aLang)+',所以用'+langLabel(aLang)+'的版本。</span></div>',
         {cls:'vwhy'});
    }else h+='<div class="vd-row"><span class="vd-agent">'+ic('bot')+' '+esc(AGENT)+' 還沒判(還沒準備履歷)</span></div>';
    return h+contentHint+'</div>';
  }
  // 收起來那一行:寄哪份履歷、什麼語言、幾份附件;跟 agent 判的不一樣就標出來。
  function vdSumHTML(j){
    var p=pickOf(j), r=shipOf(j)||{}, rz=j.resume||{};
    if(!p)return '<span class="vdsum">'+ic('file-text')+' '+esc(r.problem||'還沒挑履歷')+'</span>';
    var n=cardAttachments(j).length, ch=rz.recommend&&(rz.recommend!==p.variant||(rz.lang||LANGS[0])!==p.lang);
    return '<span class="vdsum">'+ic('file-text')+' '+esc(langLabel(p.lang))+' · '+esc(r.resume_name||resumeName(p.variant))+
      (n?'<span class="vdsum-n">＋附件 '+n+' 份</span>':'')+(ch?'<b class="vdsum-ch">你改過</b>':'')+'</span>';
  }
  // ---- 📋 申請表單與 🗂 答案庫 ----
  // 答案只有一個真相:答案庫(FB.__ans__)。表單上的欄位只是指標 {q, src:'bank', k},
  // 值、依據、中文對照、題型都在答案庫那一條。履歷直接對上的(src:'rz')和刻意不填的(src:'skip')
  // 留在表單上,它們的真相是履歷。以前表單自己也帶一份值、卡上攤一長串,答案庫又一份,
  // 兩個地方兩份真相;他的話:「全部以一個地方為主就好,也就是以表單答案庫為主」。
  // 所以卡上的表單只剩一行,要看要改答案一律去答案庫。記錄只走 tools/form_record.py。
  if(!FB['__ans__'])FB['__ans__']=[];
  function ansList(){return FB['__ans__']||[];}
  function ansOf(k){var a=ansList();for(var i=0;i<a.length;i++)if(a[i].k===k)return a[i];return null;}
  function ansIndex(k){var a=ansList();for(var i=0;i<a.length;i++)if(a[i].k===k)return i;return -1;}
  function today(){var d=new Date();
    return d.getFullYear()+'-'+('0'+(d.getMonth()+1)).slice(-2)+'-'+('0'+d.getDate()).slice(-2);}
  function mdOf(d){var m=/^\d{4}-(\d\d)-(\d\d)/.exec(d||''); return m?(+m[1])+'/'+(+m[2]):(d||'');}
  function formOf(j){return (FB[j.id]&&FB[j.id].form)||null;}
  // 卡名、公司名、來源平台是後台算好跟著職缺送來的(tools/card.py label_jobs),看板不自己算
  var _cardNameDecoder=document.createElement('textarea');
  function cardName(j){var raw=typeof j==='string'?j:String((j&&(j.name||j.target))||'');
    _cardNameDecoder.innerHTML=raw.replace(/</g,'&lt;').replace(/>/g,'&gt;'); return _cardNameDecoder.value;}
  function clone(v){return v===undefined?undefined:JSON.parse(JSON.stringify(v));}
  // ---- 投遞狀態(docs/adr/0004、0005、GLOSSARY「投遞狀態」):只在後台套用。看板的按鈕送事件,後台照狀態表和這張卡的
  // 下一步收或擋,存好的那一張和新的下一步回來,看板才照著畫(#343)。按下去到後台回話之間,這張卡維持原樣、按鈕停用(PEND),
  // 不會連按兩次、也不會先畫一個後台不收的樣子再跳回來
  var EVENTS=[], INFLIGHT=[];   // 答案改了({refill: 鍵})、清掉答案({redo: 鍵}):跟下一次存檔一起送
  var PEND={};   // 按了、等後台回話的卡 → [{cmd, done, sent}]
  var WANT={};   // 在手上改了、要復原單的(edit):那一份 → 等這一包存好拿復原單的
  var REDO_DONE={};   // 清掉答案送出去、等後台回話的那幾條:拿回新的常用答案才講是清掉還是刪掉(鍵 → 要做的)
  // 按一下要後台收的:e = 事件 {ev, data} 或復原單 {back, expect}(沒有就只改欄位);set = 跟著那一下改的欄位(null = 拿掉)。
  // 回 Promise {ok, why(不收的原因), undo(復原單)}
  function act(id,e,set){var cmd=Object.assign({},e||{}); if(set&&Object.keys(set).length)cmd.set=set;
    return new Promise(function(done){(PEND[id]=PEND[id]||[]).push({cmd:cmd,done:done}); renderAll(id); scheduleSave(0);});}
  // 按一下:回話後講 msg,「復原」把後台給的復原單送回去。o.then:收了之後要做的;o.next:snack 上另一顆
  function press(id,e,set,msg,o){o=o||{};
    return act(id,e,set).then(function(r){
      if(!r.ok){snack(r.why); return r;}
      if(o.then)o.then(r);
      if(msg)snack(msg,function(){undo(r.undo);},o.next);
      return r;});}
  // 一次按好幾張(整家移除、封鎖、批次推進):收了的那幾張一起講、一起復原;extra 是一起送的復原單(封鎖名單)
  function pressAll(list,msg,extra){
    return Promise.all(list.map(function(x){return act(x[0],x[1],x[2]);})).then(function(rs){
      var ok=rs.filter(function(r){return r.ok;}), slips=[].concat.apply(extra||[],ok.map(function(r){return r.undo;}));
      var why=rs.filter(function(r){return !r.ok;})[0];
      if(typeof msg==='function')msg=msg(ok.length);
      if(msg)snack(msg,slips.length?function(){undo(slips);}:null); else if(why)snack(why.why);
      return ok;});}
  // 這張現在不能離開流程、不能換檔的原因(狀態表上的 busy):agent 正在做,或送出結果不明、要他先查。照下一步,後台擋的是同一句
  function dsBusyWhy(id){return nextOf(id).busy||null;}
  // 把卡片 HTML 裡離開流程、換檔(履歷、語言、客製或上傳自己的檔、改回原始檔)的按鈕停用並寫原因
  // (按鈕的處理那一邊也會再擋一次;換檔在正在送出時後台照狀態表不收,#338)。按了還在等後台回話的卡,每一顆都先停用
  function lockLeaving(id,h){
    if(PEND[id])return h.replace(/<button(?![^>]*\sdisabled)/g,'<button disabled title="等後台回話"');
    var why=dsBusyWhy(id);
    if(!why)return h;
    return h.replace(/<button([^>]*?)(data-back="[^"]*"|data-rm="1"|data-err="1"|data-s="(?:dislike|meh)"|data-adv="sent"|data-vd="[^"]*"|data-lg="[^"]*"|data-cust-open="[^"]*"|data-cust-action="(?:accept|clear)"(?! data-cust-orphan))/g,
      '<button disabled title="'+escA(why)+'"$1$2');}
  // 常用答案整份的下一步(後台 next_step.answers):哪幾條等你、叫你確認、先不給改、哪幾張表單在用
  function ansNext(){return NEXT.__ans__||{};}
  // 送出結果不明的卡在用的答案:先不給改(狀態表修正 14),等他查過到底送出沒有
  function ansLocked(k){return (ansNext().locked||[]).indexOf(k)>=0;}
  // 職缺標題＋開職缺原頁的連結。卡片標題和答案庫「這缺專用」的分組標題共用這一支。
  function jdTitleHTML(j){var t=inl(cardName(j));
    return /^https?:/.test(j.id)?'<a class="jd-link" href="'+escA(j.id)+'" target="_blank" rel="noopener" title="開職缺原頁">'+t+'<span class="jd-go">↗</span></a>':t;}
  // 哪幾張表單在用這條:[{j, lock}](後台照整份看板算的,這裡只列看板上畫得出來的卡)
  function ansUsers(k){var u=[]; ((ansNext().users||{})[k]||[]).forEach(function(x){var j=jobOf(x[0]); if(j)u.push({j:j,lock:!!x[1]});}); return u;}
  // 「Acme ×5 · Northwind(已投出)」:同一家合起來,全都已投遞的標出來(這一行是純文字,不放圖示)。
  function ansUseLabel(k){var g={},o=[];
    ansUsers(k).forEach(function(u){var c=companyOf(u.j); if(!g[c]){g[c]={n:0,l:0};o.push(c);} g[c].n++; if(u.lock)g[c].l++;});
    return o.map(function(c){return c+(g[c].n>1?' ×'+g[c].n:'')+(g[c].l===g[c].n?'(已投出)':'');}).join(' · ');}
  // 有 inf(我推論的那天)= 等他確認;他按 ✓ 或動手改,inf 換成 at。
  function ansPending(e){return !!(e&&e.inf);}
  function ansConfirm(e){delete e.inf;e.at=today();dirty['__ans__']=true;}
  // 還要他動手的答案:我推論的等他確認,或答案還空著等他寫(空的不給 ✓,不然一按就變成「都確認過了」)。
  function ansEmpty(e){return !String((e&&e.v)||'').trim()&&!String((e&&e.zh)||'').trim();}
  // 英文表單的答案:他看、他改的是中文(zh),英文(v)是送出用的。他改了中文,那條標 tr,
  // 我送出前照中文重翻英文(fill 收件時 form_record.retranslate),雇主網頁也跟著重打。英文答案一定要附中文。
  // 他看得懂的語言(設定 resume.read_lang):送出的答案跟它不是同一套文字,才附一份他看得懂的(zh 欄位)。
  // 跟 form_record.needs_translation 同一條。中文使用者:有英文字母、沒有中文字的答案。
  var READ=String(CFG.read_lang||'zh'), READ_CJK=/^(zh|ja|ko)(-|$)/i.test(READ),
      RL={zh:'中文',en:'英文',ja:'日文',ko:'韓文'}[READ.split('-')[0].toLowerCase()]||READ, FL=READ_CJK?'英文':'原文';
  var CJK_RE=/[\u3040-\u30ff\u3400-\u9fff\uac00-\ud7af]/;
  function isEn(s){s=String(s||''); return READ_CJK?(/[A-Za-z]/.test(s)&&!CJK_RE.test(s)):CJK_RE.test(s);}
  function ansBi(e){if(e.zh||isEn(e.v)||(e.qs||[]).some(isEn))return true;
    return ansUsers(e.k).some(function(u){return (formOf(u.j).f||[]).some(function(x){return x.k===e.k&&isEn(x.q);});});}
  // 還要他動手的答案:平台履歷的代填直接等他確認；申請表用到的照 next_step.answers 的 need 算。
  // 等 agent 重新代填的不算；他在這一頁剛確認、剛填的,存檔回來之前也先不算。
  function ansNeed(e){return !!e&&!e.redo&&(ansPending(e)||ansEmpty(e))&&
    ((e.platform&&ansPending(e))||(ansNext().need||[]).indexOf(e.k)>=0);}
  // 共用 / 這缺專用。pj=1 是這缺專用:針對某個 JD 寫的(例如「為什麼你適合這個職位」),不會被接到別的職缺;
  // 沒有 pj 是共用:關於他本人的事、他的看法,同一題直接沿用。我先判斷(pjw 寫理由),他按那顆切換就算他決定。
  function ansTogglePj(k){var ape=ansOf(k); if(!ape)return;
    if(ape.pj)delete ape.pj; else ape.pj=1; delete ape.pjw;   // 他決定了,我的理由就不留
    edit(['__ans__'],'「'+(ape.q||ape.k)+'」改成'+(ape.pj?'這缺專用':'共用'));}
  function ansWhere(e){if(!e.pj)return ansUseLabel(e.k); var us=ansUsers(e.k); if(!us.length)return '還沒有表單在用';
    return cardName(us[0].j)+(us.length>1?(' 等 '+us.length+' 個職缺'):'');}
  // 分頁籤、常用答案標題數的是這一份:叫你確認的(後台的 ask;缺證據的不叫你確認,#315)
  function ansAsk(e){return ansNeed(e)&&(ansNext().ask||[]).indexOf(e.k)>=0;}
  function ansTodo(){return ansList().filter(ansAsk);}
  // 答案改了值:用到它的停著的頁標重打(雇主網頁上還是舊字)、你已確認的確認作廢,後台照整份看板做(form_record.changed);
  // 這裡只排一個 {refill: 鍵} 跟著存檔送,存好的表單和卡回來才畫(#308、#343)
  function ansRefill(k){if(!EVENTS.some(function(x){return x.refill===k;}))EVENTS.push({refill:k}); refreshBar();}
  // ---- 填表:agent 填表單 → 使用者確認 → agent 送出(tools/fill.py) ----
  // 確認時記下的答案由後台算(form_record.approval),之後答案一改確認就作廢(後台照整份看板做)
  var APPLY={};   // 幫你填表那一輪的進度(伺服器 /api/rev 帶回來)
  // 這一輪點名的卡裡有沒有這張(進度檔:一張寫 url,好幾張寫 urls)
  function applyNamed(id){return APPLY.url===id||(APPLY.urls||[]).indexOf(id)>=0;}
  function applyBusy(id){return !!(APPLY.running&&(applyNamed(id)||!APPLY.url&&!(APPLY.urls||[]).length));}   // 整批跑的沒點名:每張都可能輪到
  // 卡上代投那一行:agent 填好了沒、截圖、要改、核准/送出。最後一關一定是他按「✅ 核准送出」。
  // 一張一隻 agent:填、改、送出都是同一段對話(apply.session),它記得自己開的是哪一頁。
  var APFIX={};   // 哪幾張正在寫「要 agent 改什麼」(只在這個分頁,不存)
  // 卡上代投那一塊:現在走到哪、下一步是哪一顆(只有一顆主按鈕)、被什麼擋住(原因直接寫出來,手機沒有滑鼠提示)。
  // 卡上那一行、按鈕、要不要列進「這一頁要你處理的」、🚀 填表進度放哪一格,全部是後台下一步的 view(next_step.view),
  // 三處只照它畫,看板不自己比投遞狀態(#293、#343)。這裡只疊上幫你填表正在跑這一張(進度從 /api/rev 來)
  var AP_BTN={fill:'data-runone="apply|',fix:'data-applyfixopen="',clear:'data-applyclear="',actsent:'data-actsent="',
              submit:'data-applysubmit="',unapprove:'data-unapprove="',approve:'data-approve="',rm:'data-rm="1" data-for="'};
  function apBtnHTML(b,u){
    var tip=b.off?' disabled title="'+escA(b.off)+'"':b.b==='approve'?' title="先看過頁面再按;按了之後同一隻 '+AGENT+' 在那一頁送出,8 秒內可以復原"':'';
    return '<button class="stage-b'+(b.b==='approve'?' ap-approve':'')+(b.adv?' adv':'')+(b.main?' ap-main':'')+'" type="button" '+
      AP_BTN[b.b]+u+'"'+tip+'>'+icLead(b.ic)+esc(b.label)+'</button>';}
  // 填表不會停在待確認的答案,擋的是「確認送出」;只算這張卡目前用到的(後台算的 ask:表單欄位加上平台履歷的專用答案,0 欄的卡也有)
  function ownAsk(j){return (nextOf(j.id).ask||[]).length;}
  function apShotHTML(x,id){
    // 截圖要用 agent 的瀏覽器,伺服器只收 POST:是按鈕不是連結(連結另開分頁送的是 GET)
    if(x[0]==='live')return '<button class="ap-shot" type="button" data-livego="'+escA(id)+'">'+esc(x[2])+'</button>';
    if(x[0]==='proof')return '<figure class="ap-proof"><a href="/api/evidence?u='+encodeURIComponent(id)+'&amp;f='+encodeURIComponent(x[1])+'" target="_blank" rel="noopener"><img alt="" src="/api/evidence?u='+encodeURIComponent(id)+'&amp;f='+encodeURIComponent(x[1])+'"></a><figcaption>'+esc(x[2])+'</figcaption></figure>';
    return evLink(id,x[1],x[2]);}
  var NO_VIEW={line:[['idle','還沒拿到這張的下一步,等一下會自己更新']],buttons:[],shots:[],fill:{kind:'todo'}};
  function cardState(j){
    var v=nextOf(j.id).view||NO_VIEW, u=escA(j.id), live=applyBusy(j.id), busy=live||!!v.busy, rs=live?APPLY.stage:v.stage;
    var S={locked:!!v.locked, busy:busy, rf:v.rf||0, up:!!v.up, eye:!!v.eye&&!live, todo:busy?'':(v.todo||''),
           fill:live?{kind:'run'}:v.fill, runStage:rs};
    if(S.locked)return S;
    var line=v.line||[], btns=v.buttons||[], shots=v.shots||[], why=busy?'':(v.why||'');
    S.fix=busy?[]:btns.filter(function(b){return b.main&&!b.off&&(b.b==='rm'||b.b==='fill');});   // 「要你處理的」那一列也放的解法
    if(live){line=[['run',AGENT+' '+({submit:'正在送出',fix:'正在改'}[rs]||'正在填')+'…',{ic:'hourglass'}]]; btns=[];
      shots=shots.filter(function(x){return x[0]!=='live';});}
    // 確認後排在後台等著送的那幾秒(還能按復原、取消確認):這時不給「▶ 送出」,他照著按反而跟排好的撞上
    else if(v.soon&&v.due){line=[['okb','你已確認,幾秒後 '+AGENT+' 開始送出(按下面的「復原」可以取消)',{ic:'circle-check'}]];
      btns=btns.filter(function(b){return b.b!=='submit';}); S.todo='';}
    var inlineShots={}, lic=line===v.line?(v.line_ic||[]):[];
    var st=line.map(function(x,i){
      var lead=icLead((x[2]&&x[2].ic)||lic[i]);
      if(x[0]==='okb')return '<b class="ap-ok">'+lead+esc(x[1])+'</b>';
      var sync=x[2]&&x[2].sync, body=lead+esc(x[1]);
      if(sync&&x[2].shot_index!=null){var si=x[2].shot_index;
        body+=shots[si]?apShotHTML(shots[si],j.id):'';}
      if(sync&&x[2].shot_indices){
        body=x[2].shot_indices.map(function(i){inlineShots[i]=true;return shots[i]?apShotHTML(shots[i],j.id):'';}).join('');
        return '<span class="ap-sync-row ap-sync-shots">'+body+'</span>';
      }
      if(sync&&x[2].full)body=fold('sync:'+j.id+':'+i,esc(x[1]),'<pre>'+esc(x[2].full)+'</pre>',{cls:'ap-sync-detail'});
      return '<span class="ap-'+x[0]+(sync?' ap-sync-row':'')+'">'+body+'</span>';
    }).join('');
    // 公司申請頁上的履歷那一塊(proof)排在第一行狀態正下方:手機打開卡片第一眼就看到,不被後面的平台履歷清單擠到底
    var proofs=shots.map(function(x,i){return x[0]==='proof'&&!inlineShots[i]?apShotHTML(x,j.id):'';}).join('');
    if(proofs){var cut=st.indexOf('</span>')+7; st=cut>6?st.slice(0,cut)+proofs+st.slice(cut):proofs+st;}
    // 一張卡第一層只有一個決定(#807 第 5 點):下一步算出來的主按鈕留在這裡,其他收進卡上的 ⋯(actRow 的 S.rest)
    // 沒有算出主按鈕(例如確認失效只剩「取消確認」)就拿第一顆按得下去的,第一層不會空著
    var first=btns.filter(function(b){return b.main;})[0]||btns.filter(function(b){return !b.off;})[0];
    S.rest=btns.filter(function(b){return b!==first;}).map(function(b){return apBtnHTML(b,u);}).join('');
    S.html='<div class="ap-line'+(first&&!why?' go':'')+(why?' blocked':'')+'"><div class="ap-st">'+st+
      shots.filter(function(x,i){return !inlineShots[i]&&x[0]!=='proof';}).map(function(x){return apShotHTML(x,j.id);}).join('')+'</div>'+
      ((v.evidence||[]).length||(v.rounds||[]).length?marksFold('apev:'+j.id+':'+(((FB[j.id]||{}).apply||{}).at||''),v.evidence,roundLink(j.id,v.rounds),j.id)
        :v.rounds?roundLink(j.id):'')+
      (why?'<div class="ap-why">'+esc(why)+'</div>':'')+
      (first?'<div class="ap-acts">'+apBtnHTML(first,u)+'</div>':'')+
      (btns.some(function(b){return b.b==='fill';})&&ownAsk(j)?'<p class="ap-hint">送出前要先確認 '+ownAsk(j)+' 條答案</p>':'');
    return S;
  }
  function applyLineHTML(j){
    var S=cardState(j); if(S.locked)return '';
    var a=(FB[j.id]||{}).apply||{}, u=escA(j.id);
    var fix=(APFIX[j.id]&&S.up)?'<div class="ap-fix"><input class="ap-note" type="text" data-applynote="'+u+
        '" placeholder="要 '+AGENT+' 改什麼'+(S.rf?'(只是照新答案重打可以不寫)':'')+'"><button class="stage-b adv" type="button" data-applyfix="'+u+
        '">交給 '+AGENT+'</button><button class="stage-b" type="button" data-applyfixopen="'+u+'">取消</button></div>':'';
    return S.html+fix+'</div>';
  }
  // 卡上的表單只剩一行:哪個平台、幾欄、還差什麼。
  function formLineHTML(j,ap){
    if(ap!=='ship'&&ap!=='sent')return '';
    var fm=formOf(j);
    // 還沒有表單時 applyLineHTML 那一行(「Agent 還沒填這張」)已經說了,不再多一行「表單還沒填」
    if(!fm)return ap==='ship'?applyLineHTML(j):'';
    var fields=fm.f||[], head=esc(fm.plat||'表單')+' · '+fields.length+' 欄';
    if(fm.lock){var sent=((FB[j.id]||{}).apply||{}).sent||{};
      return '<div class="fm-line">'+ic('lock')+' '+head+' · '+esc(mdOf(fm.at))+' 送出'+(sent.at?' '+evLink(j.id,sent.ev,'送出時的截圖')+' '+roundLink(j.id,sent.rounds):'')+'</div>'+fillChangesHTML(sent.changes_since_fill,j.id);}
    var td=nextOf(j.id).ask||[], rf=fields.filter(function(x){return x.refill;}).length;
    // 先看有沒有待確認的答案;0 欄只照實說沒有欄位紀錄,不猜原因(一鍵應徵、讀過了真的沒欄位,都會是 0 欄)
    // 答案確認完也不等於可以投:最後那一步永遠是我把要上傳的 PDF 傳給他、等他說「可以投遞」。
    var answerStatus=td.length?'<b>'+ic('triangle-alert')+' '+td.length+' 條答案等你確認</b><button class="fm-go" type="button" data-ansgo="'+escA(td[0])+'">去常用答案看</button>'
      :!fields.length?'沒有欄位紀錄':ic('circle-check')+' 答案都確認過了';
    return '<div class="fm-line '+(td.length?'need':'ok')+'">'+ic('clipboard-list')+' '+head+' · '+answerStatus+
      (rf?'<span class="fm-rf">'+ic('pencil')+' '+rf+' 欄雇主網頁待重打</span>':'')+'</div>'+formListHTML(j,fm)+applyLineHTML(j);
  }
  // 改前那頁、改後那頁的一種關係叫什麼:不同分頁就寫兩個分頁,網址不同就寫兩個網址(sync.page_row、fill._change_report)
  function pairTitle(page){
    var b=page.before_url||'', a=page.after_url||'', bt=page.before_title||'', at=page.after_title||'';
    var before=b?(bt?bt+'（'+b+'）':b):'那一頁', after=a?(at?at+'（'+a+'）':a):'那一頁';
    if(b&&a&&b!==a)return before+' → '+after;
    return (a&&at?after:'')|| (b&&bt?before:'') || page.page_url || a || b || '那一頁';
  }
  // 清單上的一個標記:誰說的(程式讀到/程式沒比到/agent 說的,後台 marks.SOURCE 標好的)加那句話;同步清單、填表紀錄共用這一個畫法
  function srcTag(src){return src?'<small class="src-tag" data-src="'+escA(src)+'">'+esc(src)+'</small>':'';}
  // id:那張卡(填表的證據附截圖、原文時用)
  function markHTML(m,id){
    var said=m&&m.code==='AGENT_WORDS'&&String(m.text||'').indexOf('agent 說：')!==0?'agent 說：':'';
    return m&&m.text?'<div class="cfg-help">'+srcTag(m.source)+' '+esc(said+m.text)+
      (m.full?'<pre>'+esc(m.full)+'</pre>':'')+(m.shots||[]).map(function(x){return ' '+evLink(id,x[0],x[1]);}).join('')+'</div>':'';
  }
  // 一串標記第一層只寫每種來源幾則,每一句與截圖收進「看證據」;每一則都還在,只是不各佔一行(#807 第 1 點、ADR-0009)
  function marksFold(key,marks,extra,id){
    marks=(marks||[]).filter(function(m){return m&&m.text;});
    if(!marks.length&&!extra)return '';
    var n={}, order=[]; marks.forEach(function(m){var k=m.source||''; if(!(k in n)){n[k]=0; order.push(k);} n[k]++;});
    var head=order.map(function(k){return srcTag(k)+' '+n[k];}).join(' ')+' <span class="ev-open">看證據</span>';
    return fold(key,head,(extra||'')+marks.map(function(m){return markHTML(m,id);}).join(''),{cls:'ev-fold'});
  }
  // 一頁的小標籤:逐處比過是程式讀到的,沒逐處比就是程式沒比到
  function pageTag(page){return srcTag(page.compared===false?'程式沒比到':'程式讀到');}
  function fillChangesHTML(report,id){
    if(!report||typeof report!=='object')return '';
    var marks=marksFold('fillmarks:'+id+':'+(report.round_id||''),report.marks);
    var pages=(report.pages||[]).map(function(page){
      var title=pairTitle(page), shots=evLink(id,page.before_shot,'改前截圖')+' '+evLink(id,page.after_shot,'改後截圖');
      var details=page.compared?(page.changes||[]).map(function(change){
        return '<div class="cfg-sync-pair"><div><b>改前</b><pre>'+esc((change.before_parts||[]).join('\n')||'（沒有原文）')+
          '</pre></div><div><b>改後</b><pre>'+esc((change.after_parts||[]).join('\n')||'（沒有新原文）')+'</pre></div></div>'+(shots.trim()?'<div class="cfg-help">'+shots+'</div>':'');
      }).join(''):'<div class="cfg-help">'+esc(page.reason||'沒比到')+' '+shots+'</div>';
      return fold('fillpage:'+id+':'+(report.round_id||'')+':'+title,pageTag(page)+' '+esc(title),details,{cls:'cfg-sync-page'});
    }).join('');
    if(!marks&&!pages)return '';
    return '<div class="cfg-sync-list"><b>'+esc(report.heading||'填好後到送出前的頁面紀錄')+'</b>'+marks+pages+'</div>';
  }
  // 表單逐欄對照(他看得懂的語言,設定 resume.read_lang):題目用 agent 交件時給的翻譯(qz),答案用答案庫的翻譯(zh);對著右邊的頁面截圖看
  function formListHTML(j,fm){
    var f=fm.f||[]; if(!f.length)return '';
    var rows=f.map(function(x){
      var e=x.k?ansOf(x.k):null, val=x.src==='skip'?'(留空'+(x.why?':'+x.why:'')+')':e?(e.zh||e.v||''):(x.v||'');
      return '<div class="fm-row"><span class="fm-q">'+esc(x.qz||x.q)+'</span><span class="fm-v">'+esc(val)+'</span></div>';
    }).join('')+((((FB[j.id]||{}).apply||{}).uploaded)||[]).map(function(n){   // 上傳欄不是文字格,另外列:申請頁上就是這個檔名
      return '<div class="fm-row"><span class="fm-q">'+ic('paperclip')+' 上傳的檔</span><span class="fm-v">'+esc(n)+'</span></div>';}).join('');
    // agent 照規矩沒填、留給他的格子不收進折疊:只收在裡面他不會知道有一格要自己補(#438)
    var left=f.filter(function(x){return x.src==='skip';});
    var leftHTML=left.length?'<div class="fm-line fm-left">'+ic('pencil')+' 沒填、留給你看的 '+left.length+' 欄：'+esc(left.slice(0,3).map(function(x){
      return (x.qz||x.q)+(x.why?'（'+x.why+'）':'');}).join('、'))+(left.length>3?'…（全部在下面逐欄對照）':'')+'</div>':'';
    return leftHTML+fold('fmlist:'+j.id,ic('list-checks')+' 逐欄'+RL+'對照('+f.length+' 欄)','<div class="fm-list">'+rows+'</div>',{cls:'fm-fold'});
  }
  // 🗂 答案庫面板。收起時一條一行字(題目或在用的公司、答案前段、「我推論的」、✓),點那一列才展開能改的欄位。
  // 同一題有好幾個答案(各職缺的「為什麼對這個職位有興趣」)排在一起,題目只寫一次。
  var ansQuery='';
  function ansTxt(e){return [e.q,e.v,e.zh,e.why,(e.qs||[]).join(' '),ansUseLabel(e.k),ansWhere(e)].join(' ').toLowerCase();}
  function wordsOf(s){s=s||''; return /[一-鿿]/.test(s)?s.length:s.split(/\s+/).filter(Boolean).length;}
  // 英文表單的上限都是字數(words),中文的算字元。取用到它的表單裡最緊的那個。
  function ansLim(k){var m=0; ansUsers(k).forEach(function(u){(formOf(u.j).f||[]).forEach(function(x){
    if(x.k===k&&x.lim&&(!m||x.lim<m))m=x.lim;});}); return m;}
  // 一條答案現在是哪一種(順序就是優先順序):收起那一行的標籤(ansHeadHTML)和展開後的說明(ansMetaText)共用這一個判斷
  function ansState(e){var p=ansPending(e); return e.redo?'redo':ansEmpty(e)?'empty':(p&&e.noev)?'noev':p?'pending':'';}
  function ansMetaText(e){var use=ansUseLabel(e.k), st=ansState(e);
    var what=st==='redo'?'↻ 答案清掉了,下一輪 '+AGENT+' 會代填':st==='empty'?'⚠ 答案還空著,等你寫'
      :st==='noev'?'⚠ 沒附截圖,不叫你確認('+e.noev+');讓 '+AGENT+' 重填那張':st==='pending'?'⚠ 我 '+mdOf(e.inf)+' 推論的,等你確認'
      :e.at?'你 '+mdOf(e.at)+' 確認':'你自己加的';
    return what+
      (use?('　用在:'+use):'　還沒有表單在用')+((e.qs&&e.qs.length)?('　見過的問法:'+e.qs.join(' / ')):'');}
  // 收起時那一行(整列重畫和打字當下就地更新共用這一支):題目、狀態、共用/這缺專用、用在哪、中文優先的答案前段、✓。
  // where=false:已經在那個職缺的分組底下,不再重複寫職缺名稱。
  function ansHeadHTML(e,title,where){
    var p=ansPending(e), em=ansEmpty(e), use=where===false?'':ansWhere(e), st=ansState(e);
    var tag={redo:'等 '+AGENT+' 代填',empty:'等你寫',noev:'沒附截圖',pending:'我推論的'}[st]||(e.tr?ic('pencil')+' '+FL+'待重翻(幫你填表時會翻)':'');
    return '<span class="ans-hmain"><span class="ans-hq"><span class="ans-hqt">'+esc(title)+'</span>'+
        (tag?'<span class="ans-tag'+(e.tr&&!p&&!em?' tr':'')+'">'+tag+'</span>':'')+
        '<button class="ans-pj'+(e.pj?' job':'')+'" type="button" data-anspj="'+escA(e.k)+'">'+(e.pj?'這缺專用':'共用')+'</button>'+
        (use&&use!==title?'<span class="ans-use">'+esc(use)+'</span>':'')+'</span>'+
        '<span class="ans-hv">'+(em?'<i>(空白,點開用'+RL+'寫就好)</i>':esc(e.zh||e.v))+'</span></span>'+
      (p&&!em&&e.ev?evLink(e.ev.u,e.ev.f,'那一頁的截圖'):'')+
      (p&&!em&&!e.noev?'<button class="fm-b take ans-ok" type="button" data-ansok="'+escA(e.k)+'">'+ic('check')+' 這樣可以</button>':'');
  }
  // 一輪的指示、交件單、agent 動作紀錄、程式讀到的頁(/api/evidence-folder),每一種工作都用這一顆。
  // rounds:那幾輪的夾名(一個或一串);升級前沒記的照實說沒有
  function roundLink(u,rounds,attr){rounds=[].concat(rounds||[]).filter(Boolean);
    return rounds.length?'<a class="ap-shot"'+(attr||'')+' href="/api/evidence-folder?c='+encodeURIComponent(u||'')+
      rounds.map(function(r){return '&amp;r='+encodeURIComponent(r);}).join('')+'" target="_blank" rel="noopener">開啟這輪證據</a>'
      :'<span class="n">沒有記下這一輪的證據</span>';}
  // 程式自己截的那一頁(那張卡的證據夾,#315):要他確認或處理的事都附一張,點了開圖
  function evLink(u,f,label){return (u&&f)?'<a class="ap-shot" href="/api/evidence?u='+encodeURIComponent(u)+'&amp;f='+encodeURIComponent(f)+
    '" target="_blank" rel="noopener">'+esc(label)+'</a>':'';}
  function ansRowHTML(e,title,where){
    var p=ansPending(e), em=ansEmpty(e), k=escA(e.k), us=ansUsers(e.k), lim=ansLim(e.k), n=wordsOf(e.v);
    var long=/^(txt|op)$/.test(e.kind||'')||(e.v||e.zh||'').length>70||/\n/.test(e.v||e.zh||'');
    var ro=ansLocked(e.k)?' readonly title="有一張用到這條的卡送出結果不明,查應徵進度查清楚送出沒有之前不能改"':'';
    function box(f,val,ph,cls){return long
      ?'<textarea class="ans-t ans-ta'+(cls||'')+'" rows="3" data-ansk="'+k+'" data-ansf="'+f+'" placeholder="'+ph+'"'+ro+'>'+esc(val||'')+'</textarea>'
      :'<input class="ans-t'+(cls||'')+'" data-ansk="'+k+'" data-ansf="'+f+'" value="'+escA(val||'')+'" placeholder="'+ph+'"'+ro+'>';}
    var body='<div class="ans-body">'+
      '<label class="ans-f"><span>問題</span><input class="ans-t ans-q" data-ansk="'+k+'" data-ansf="q" value="'+escA(e.q||'')+'" placeholder="這題怎麼問"></label>'+
      (ansBi(e)
        ?'<label class="ans-f"><span>'+RL+'</span>'+box('zh',e.zh,'用'+RL+'寫就好,我送出前翻成'+FL)+'</label>'+
         '<label class="ans-f"><span>'+FL+'</span>'+box('v',e.v,'送出用,我照上面的'+RL+'翻',' ans-en')+'</label>'
        :'<label class="ans-f"><span>答案</span>'+box('v',e.v,'答案')+'</label>')+
      (lim?'<div class="ans-lim'+(n>lim?' over':'')+'">'+(ansBi(e)?FL+'上限 ':'上限 ')+lim+' · 現 '+n+'</div>':'')+
      '<label class="ans-f"><span>依據</span><textarea class="ans-t ans-why ans-ta" rows="1" data-ansk="'+k+'" data-ansf="why" placeholder="依據 / 備註(選填)">'+esc(e.why||'')+'</textarea></label>'+
      '<div class="ans-sc">'+(e.pj?'這缺專用:只給下面這個職缺用,不會被接到別的表單。':'共用:同一題的表單直接沿用。')+
        (e.pjw?'<span class="ans-scw">我這樣分的理由:'+esc(e.pjw)+'(不對就按上面那顆切換)</span>':'')+'</div>'+
      (e.pj&&us.length?'<div class="ans-jd">'+us.map(function(u){return '<div>'+jdTitleHTML(u.j)+(u.lock?' '+ic('lock')+' 已投出':'')+'</div>';}).join('')+'</div>':'')+
      '<div class="ans-meta">'+esc(ansMetaText(e))+'</div>'+
      // 刪除永遠按得到,也都能復原。還沒送出的表單在用的,按了是「清掉答案」:題目留著,下一輪 agent 代填
      // (在不在用照下一步的 __ans__:後台看整份看板算,不在看板上的卡也算)。
      '<div class="ans-acts"><button class="ans-del" type="button" data-ansd="'+k+'">'+
        (((NEXT.__ans__||{}).in_use||[]).indexOf(e.k)>=0?'清掉答案':'刪除這條')+'</button></div></div>';
    return fold('ans:'+e.k,ansHeadHTML(e,title||e.q||'(還沒寫問題)',where),body,{cls:'ansrow'+(p||em?' pend':''),attr:' data-k="'+k+'" data-txt="'+escA(ansTxt(e))+'"'});
  }
  // 共用的按題目排在一起(同一題好幾個答案,題目只寫一次);這缺專用的按職缺排在一起,標題就是那個職缺,點了開職缺原頁。
  function ansGroupsHTML(list){
    var g={},o=[]; list.filter(function(e){return !e.pj;}).forEach(function(e){var q=e.q||''; if(!g[q]){g[q]=[];o.push(q);} g[q].push(e);});
    var h=o.map(function(q){var es=g[q]; if(es.length===1||!q)return es.map(function(e){return ansRowHTML(e);}).join('');
      return '<div class="ans-qgrp"><div class="ans-qgrp-h">'+esc(q)+' <span class="n">'+es.length+'</span></div>'+
        es.map(function(e){return ansRowHTML(e,ansUseLabel(e.k)||'還沒有表單在用');}).join('')+'</div>';}).join('');
    var jg={},jo=[]; list.filter(function(e){return e.pj;}).forEach(function(e){var u=ansUsers(e.k)[0], id=u?u.j.id:'';
      if(!jg[id]){jg[id]={j:u&&u.j,es:[]};jo.push(id);} jg[id].es.push(e);});
    return h+jo.map(function(id){var G=jg[id];
      return '<div class="ans-qgrp ans-jgrp"><div class="ans-qgrp-h">'+(G.j?jdTitleHTML(G.j):'還沒有表單在用')+'</div>'+
        G.es.map(function(e){var n=ansUsers(e.k).length;   // 同一個答案好幾個職缺在用(地點選單):排在第一個底下,標題寫共幾個
          return ansRowHTML(e,(e.q||'(還沒寫問題)')+(n>1?' · 共 '+n+' 個職缺':''),false);}).join('')+'</div>';}).join('');
  }
  function ansSectionHTML(){
    var a=ansList(), td=ansTodo().length, drafts=ansQDraftKeys().length;
    // 用得多的在前;待確認的放上面,確認過的收在「已確認」裡。
    var srt=a.map(function(e,i){return {e:e,i:i,u:ansUsers(e.k).length};})
      .sort(function(x,y){return (y.u-x.u)||(x.i-y.i);}).map(function(o){return o.e;});
    var pl=srt.filter(ansNeed), dl=srt.filter(function(e){return !ansNeed(e);});
    var body='<p class="ans-hint">填表單的答案只放這裡,表單上只記用了哪一條。「共用」的同一題直接沿用,「這缺專用」的只給那個職缺;是哪一種我先判斷,按那顆就能切換。我推論的標「我推論的」,你確認一次,用到它的每張表單一起算過。</p>'+
      '<div class="ans-tools">'+(a.length>8?'<input class="ans-find" type="search" placeholder="搜尋常用答案(題目、答案、公司)" value="'+escA(ansQuery)+'">':'')+
      '<button class="fm-b" type="button" data-ansadd="1">＋ 新增一條</button>'+
      (td||drafts?'<button class="fm-b" type="button" data-ansq="1">逐條查看待確認答案'+(drafts?' · '+drafts+' 個草稿':'')+'</button>':'')+
      '</div><p class="ans-no-results" hidden></p>'+
      (a.length?'':'<p class="ans-empty">還是空的。我在表單裡推論出來的答案會先放進來,你也可以自己按「新增」。</p>')+
      (pl.length?'<div class="ans-grp">'+ansGroupsHTML(pl)+'</div>':'')+
      (dl.length?fold('ans:done','已確認 <span class="n">'+dl.length+'</span>',ansGroupsHTML(dl),{cls:'ans-done'}):'');
    return fold('ans','常用答案 <span class="n">'+a.length+'</span>'+(td?'<span class="ans-pendn">'+td+' 條待你確認</span>':''),
      body,{cls:'applygrp ans-d',hcls:'applyhd'});
  }
  // 搜尋:只藏起不符的列(不重畫,游標不會跑);同一題的整組都藏起來就連題目一起藏。
  function ansApplyFilter(){var q=(ansQuery||'').trim().toLowerCase();
    var visible=0; document.querySelectorAll('#app .ans-d .ansrow').forEach(function(r){r.hidden=!!q&&(r.getAttribute('data-txt')||'').indexOf(q)<0; if(!r.hidden)visible++;});
    document.querySelectorAll('#app .ans-d .ans-qgrp').forEach(function(g){g.hidden=!g.querySelector('.ansrow:not([hidden])');});
    var empty=document.querySelector('#app .ans-d .ans-no-results');
    if(empty){empty.hidden=!q||visible>0; if(q&&!visible)empty.textContent='找不到符合「'+ansQuery.trim()+'」的答案；搜尋題目、答案或公司名稱。';}
    var dn=document.querySelector('#app .ans-done'); if(dn&&q)dn.open=true;}
  // 按鈕的復原:記下那一條原本的樣子,復原就整條放回去(同一個物件,表單指向它的 k 不變)。
  // 收起一條時,如果是他剛按「新增」什麼都沒寫的空白條,順手丟掉,免得答案庫堆一堆空列。
  function ansPurgeBlank(k){var e=ansOf(k);
    if(!e||(e.q||'').trim()||(e.v||'').trim()||(e.why||'').trim()||ansUsers(k).length)return false;
    ansList().splice(ansIndex(k),1); delete FOLD['ans:'+k]; dirty['__ans__']=true; scheduleSave(900); return true;}
  // 他看得懂的那份原始履歷改了、這個語言沒改(resume_langs.behind):只提醒,同步和投遞照常(#552)
  var LANGBEHIND=CFG.lang_behind||{};
  function langBehindHTML(id,lang){var b=LANGBEHIND[id+'|'+lang]; return b?
    '<div class="cfg-row"><span class="cfg-file pending">'+ic('triangle-alert')+' '+esc(b.msg)+'</span>'+
    '<button class="cfg-b" type="button" data-langok="'+escA(JSON.stringify({id:id,lang:lang}))+'">'+esc(b.name)+'不用改</button></div>':'';}
  document.addEventListener('click',function(e){var b=e.target.closest&&e.target.closest('[data-langok]'); if(!b)return;
    b.disabled=true;
    fetch('/api/settings/resume_lang_ok',{method:'POST',headers:{'Content-Type':'application/json'},body:b.getAttribute('data-langok')})
      .then(function(r){return r.json().then(function(d){if(!r.ok)throw Error(d.msg||'後台沒收'); return d;});})
      .then(function(d){LANGBEHIND=d.lang_behind; renderCuts(); if(CFGD)renderCfg(); snack('記下了：目前這兩份算一致');})
      .catch(function(err){b.disabled=false; snack('沒有記下：'+err.message);});});
  // 「正在準備」最上面:有哪些履歷、agent 照什麼挑。履歷在「⚙ 設定」頁改,這裡只顯示。
  function cutsSectionHTML(){
    var late=Object.keys(LANGBEHIND).length;
    var list=RESUMES.map(function(v){
      return '<div class="cutcard on"><div class="cutcard-h"><span class="cutcard-nm">'+esc(v.name||v.id)+'</span></div>'+
        '<div class="cutcard-f"><span class="cutcard-k">什麼時候用</span><span>'+esc(v.when||'(沒寫)')+'</span></div>'+
        LANGS.map(function(l){return langBehindHTML(v.id,l);}).join('')+'</div>';
    }).join('')||'<p class="cuts-empty">設定裡還沒有履歷。在看板的「設定」新增。</p>';
    var body='<div class="cuts"><p class="cuts-help">按「準備履歷」時,'+esc(AGENT)+' 讀每張的 JD,照「什麼時候用」挑履歷和語言;判完你可以在卡上改。</p>'+
      '<div class="cutlist">'+list+'</div></div>';
    return fold('cuts','你的履歷<span class="fl-sum">'+RESUMES.length+' 份'+(late?' · '+ic('triangle-alert')+' '+late+' 份還沒跟上':'')+'</span>',body,{cls:'cuts-d',hcls:'cuts-sum'});
  }

  // ready 的名字講的是「你要做的決定」,不是機器狀態:履歷產出來只是前提,那一階真正在等的是
  // 你決定直接投、還是先把履歷客製過。內部 key 不動('ready'),不搬既有資料。
  var STAGE_LABEL={prep:'準備履歷',ready:'待你決定：送去「可以投了」，還是先客製',ship:'可以投了',sent:'已投出'};
  var STAGE_IC={prep:'file-pen-line',ready:'scale',ship:'rocket',sent:'send'};
  // 出錯了:哪裡錯(卡上選,存在 err);標的那天存在 err_at。只有本人會標,程式不標
  var ERR_WHY=[['link','網址打不開'],['other','指到別的缺'],['data','資料抓錯']];
  function errWhy(j){var k=(FB[j.id]||{}).err; for(var i=0;i<ERR_WHY.length;i++)if(ERR_WHY[i][0]===k)return ERR_WHY[i][1]; return '';}
  function errWhyHTML(j){var f=FB[j.id]||{};
    return '<span class="oc-row"><span class="oc-k">'+(f.err_at?'你 '+esc(mdOf(f.err_at))+' 標的':'沒記哪天標的')+(isDead(j)?'；程式當時也打不開原頁':'')+'。哪裡錯</span>'+
      ERR_WHY.map(function(w){var on=f.err===w[0]; return '<button class="oc-b'+(on?' on':'')+'" type="button" data-errwhy="'+w[0]+'" aria-pressed="'+on+'">'+w[1]+'</button>';}).join('')+'</span>';}
  var MOOD_WORD={like:'喜歡',meh:'普通',dislike:'不喜歡',grow:'差一點'};
  // 四種表態各是什麼意思:按鈕的說明、空頁、原因欄都用這一份。喜歡、差一點拿來找類似的缺(research 的 like/grow)
  var MOOD_HINT={like:'想投這張',meh:'還好,沒有想投',dislike:'不想要這種缺',
    grow:'方向對、你想做,但條件還差一點(例如要補經驗);跟喜歡一樣會拿來找類似的'};
  // 原頁失效:程式判過打不開(dead),而且他沒在「出錯了」按放回原處說頁面沒壞(live_ok)
  function isDead(j){return !!(j&&j.dead&&!(FB[j.id]||{}).live_ok);}
  // 自動推進可投遞時,這一階只剩「被擋住的」和「驗收還沒跑完的」:名字講這件事,不再是一個要他決定的關卡。
  // 直接投還是先客製,改到可投遞那張卡上決定(看過 agent 填好的頁面再決定)。
  if(FLOW.auto_advance)STAGE_LABEL.ready='待你決定:驗收過的會自動進「可以投了」;留在這裡的,卡上寫著是被擋住還是等你按';
  // 有序管線階段('' = 找工作區,不在管線內)
  // [key, icon, 標籤]:捲動後只留 icon + 數字,10 個分頁縮成一列還是全部按得到。
  // 以前開了自動推進時叫「還不能投/卡住了」,但留在這裡的不只被擋住的,還有開自動之前就在這、等你按的:
  // 分頁叫卡住了、底下卻寫「都過關」。一律叫「待你決定」,卡上各自講是被擋住還是等你按。
  var READY_NAME='待你決定';
  function tabLabel(k){for(var i=0;i<TABS.length;i++)if(TABS[i][0]===k)return TABS[i][2]; return k;}
  // 準備好的卡去哪:自動推進開著就是驗收過自動進「可以投了」,不然是送去「待你決定」
  function preparedTo(n){return FLOW.auto_advance?(n+' 張準備好了,驗收過就自動進「可以投了」'):(n+' 張送去「待你決定」');}
  var TABS=[['none','sparkles','新職缺'],['like','thumbs-up','喜歡'],['meh','meh','普通'],['dislike','thumbs-down','不喜歡'],['grow','trending-up','差一點'],['all','list','全部'],['prep','file-pen-line','準備履歷'],['ready','scale','待你決定'],['ship','rocket','可以投了'],['sent','send','已投出'],['iv','mic','面試準備'],['techerr','wrench','出錯了'],['rm','trash-2','已移除'],['cfg','settings','設定']];
  var STAGES=['prep','ready','ship','sent'];
  // 還原上次的位置。存的名稱現在已不存在(舊版的分頁、改名或刪掉的類別、標籤)就當沒存過,不開成空白頁
  try{
    var _v=JSON.parse(localStorage.getItem(VIEW_KEY)||'{}');
    if(TABS.some(function(t){return t[0]===_v.a;}))active=_v.a;
    if(catOrder.indexOf(_v.c)>=0)activeCat=_v.c;
    if(TAGS.some(function(t){return t.name===_v.f;}))activeFacet=_v.f;
    if(_v.q)searchQuery=_v.q;
    _restoreY=_v.y||0;
  }catch(e){}
  // 手機上非目前分頁只剩圖示加數字時,圖示下面那一行短名(寬度不超過圖示加數字;全名照樣在 title、aria-label)
  var TAB_SHORT={none:'新職缺',like:'喜歡',meh:'普通',dislike:'不喜歡',grow:'差一點',all:'全部',prep:'準備',ready:'待決定',ship:'可投',
    sent:'已投出',iv:'面試',techerr:'出錯了',rm:'已移除',cfg:'設定'};
  // 準備履歷那一階還沒產履歷、也不會自己開始的卡(沒在跑、自動流程沒排它):要他按「準備履歷」
  // 還沒準備履歷、自動準備開著卻不接的卡,照後台說的原因(note/tried/old)分:每張只在一種裡
  function prepWhyIds(why){return onPage('prep').filter(function(j){return !rzBuilt(j)&&nextOf(j.id).prep_why===why;}).map(function(j){return j.id;});}
  function prepWaiting(){return onPage('prep').filter(function(j){return !rzBuilt(j)&&autoDo(j.id)!=='prep';});}
  var PREP={};   // 準備履歷的進度(伺服器 /api/rev 帶回來);函式在 syncFromServer 旁邊
  // 投出去之後的結果。不是新的管線階段:投過就是投過,卡片的 app 一直是 'sent'
  // (可投遞包封存、reconcile、104 對帳都靠這個認),結果另外記在 oc 這一欄。
  // 分法照主流求職追蹤:Huntr/Teal 是「面試、offer」往前走,結案分「沒錄取、沒回音、我退出」;
  // Greenhouse 另外記在哪一關被刷,所以每個結果第一次出現的日期都留著(oc_at),
  // 面試後沒錄取跟連面試都沒有,算得出來。
  var OC=[['','hourglass','等回音'],['iv','messages-square','面試中'],['offer','party-popper','Offer'],['rej','x','沒錄取'],['ghost','bell-off','沒下文'],['wd','undo-2','我不去了']];
  var OC_END={rej:1,ghost:1,wd:1};
  // 再投一次:被拒(或一直沒下文)過一陣子、履歷也更新了,同一個缺再投。上一次那一輪(投遞日、寄出的版本、結果、查回音、鎖住的表單)整份收進 tries,
  // 不刪;卡片回到可投遞,答案庫照舊,表單重填。「退回可投遞」是「當作沒投成」,會把紀錄洗掉,兩個不一樣。
  var AGAIN_OC={rej:1,ghost:1};
  // ghost_no(他說過「這張不要記沒下文」)是上一次那一輪的事:留在外面,新的一次永遠不會自動記沒下文
  // (上一次收進 tries 的是哪幾欄,寫在投遞狀態表的「再投一次」那一格)
  // 「沒送成」收進投遞歷史的那幾輪也算一次投遞(自動流程算第幾輪也是 tries + history):上一次是沒送成,就寫他說 agent 看錯了
  function triesHTML(f){
    var t=(f&&f.tries)||[], u=((f&&f.history)||[]).filter(function(h){return h&&h.event==='undo_sent';});
    if(!t.length&&!u.length)return '';
    var last=t[t.length-1], lu=u[u.length-1], lua=lu&&(lu.sent_at||((lu.apply||{}).sent||{}).at||'');
    var n='<div class="fm-line">'+ic('repeat')+' 第 '+(t.length+u.length+1)+' 次投遞 · 上次 ';
    // 兩種都有時看哪一次比較晚(沒送成那一輪沒有日期的舊資料當成比較早)
    if(lu&&(!last||String(lua).slice(0,10)>=String(last.sent_at||'').slice(0,10)&&lua))
      return n+(lua?esc(mdOf(lua))+' ':'')+esc(AGENT)+' 以為送出了,你說沒送成(它看錯了,當時的證據收在投遞歷史)</div>';
    var end=last.oc&&last.oc_at&&last.oc_at[last.oc];
    return n+esc(mdOf(last.sent_at||''))+' 投'+(last.oc?(end?','+esc(mdOf(end)):'')+' '+esc(ocLabel(last.oc)):'')+'</div>';
  }
  function ocLabel(k){for(var i=0;i<OC.length;i++)if(OC[i][0]===k)return OC[i][2];return k;}
  function reachedIv(f){var a=f.oc_at||{};return !!(a.iv||a.offer||f.oc==='iv'||f.oc==='offer');}
  function reachedOffer(f){return !!((f.oc_at||{}).offer||f.oc==='offer');}
  function replied(f){return reachedIv(f)||!!(f.oc_at||{}).rej||f.oc==='rej';}   // 沒錄取也是一種回音
  function mmdd(d){return d?String(d).slice(5).replace('-','/'):'';}
  function counts(){var c={};
    // 面試頁也畫出已結束但仍留有題目的場次。
    TABS.forEach(function(t){c[t[0]]=onPage(t[0]).length+(t[0]==='iv'?ivEndedIds().length:0);});
    return c;}
  // 規矩檢查(tools/board_check.py)用:每張卡該在哪一頁、數字怎麼算,跟畫面用同一套。只讀。
  window.__jobsalvoFlow={counts:counts,
    tabOf:placeOf, hidden:function(){return jobs.filter(function(j){return !placeOf(j.id);}).length;},
    total:function(){return jobs.length;}, fb:function(id){return JSON.parse(JSON.stringify(FB[id]||{}));}};
  // 分頁分三組,長相就講清楚它們是不同的東西:
  //  找工作 = 照你的表態篩(待評估、喜歡…);投遞流程 = 一條往右走的線(準備 › 決定 › 可投遞 › 已投遞 › 面試);
  //  其他 = 技術錯誤、已移除、設定。以前 14 顆長一樣排一排,看不出流程往哪走。
  var TAB_GRP={none:'find',like:'find',meh:'find',dislike:'find',grow:'find',all:'find',
    prep:'flow',ready:'flow',ship:'flow',sent:'flow',iv:'flow',techerr:'misc',rm:'misc',cfg:'misc'};
  var TAB_GRP_T={find:'找工作',flow:'投遞流程',misc:'出錯與設定'};
  var TAB_GRP_IC={find:'briefcase',flow:'send',misc:'menu'};
  // 手機底部三組導覽:按一組回到那一組上次停的分頁(記在這台裝置)
  var LASTTAB={}; try{LASTTAB=JSON.parse(localStorage.getItem('jobsalvo.lasttab')||'{}')||{};}catch(e){}
  // 桌機側欄收起來剩一條窄欄(圖示加張數,每一頁、每個數字照樣點得到);記在 localStorage,讀不到就是展開
  var SIDEOFF=false; try{SIDEOFF=localStorage.getItem('jobsalvo.side')==='off';}catch(e){}
  function sideSet(off){SIDEOFF=off; document.body.classList.toggle('side-off',off);
    try{if(off)localStorage.setItem('jobsalvo.side','off'); else localStorage.removeItem('jobsalvo.side');}catch(e){}
    [].forEach.call(document.querySelectorAll('[data-sidetog]'),function(b){b.setAttribute('aria-expanded',String(!off)); b.setAttribute('aria-label',off?'展開側欄':'收起側欄');});}
  sideSet(SIDEOFF);
  document.addEventListener('click',function(e){var b=e.target.closest&&e.target.closest('[data-sidetog]'); if(!b)return;
    var fromHd=!!b.closest('#hdr'); sideSet(!SIDEOFF);
    var to=document.querySelector(fromHd?'#tabs [data-sidetog]':'#hdr [data-sidetog]'); if(to)try{to.focus();}catch(err){}});
  // 每一頁頂端的一句:這頁要做什麼。一句只講一件事,手機上要放得進一行
  var PAGE_DESC={none:'新進板的職缺,一張一張看過、表態。',like:'想投的職缺;挑好的送去準備履歷。',meh:'還好、沒有想投的職缺。',
    dislike:'不想要的這種缺。',grow:'方向對,條件還差一點;會拿來找類似的。',all:'看板上所有職缺。',
    prep:AGENT+' 替每張卡準備要寄的檔案。',ready:FLOW.auto_advance?'驗收過的會自動進「可以投了」。':'送去「可以投了」,或先客製。',
    ship:AGENT+' 幫你填表,你確認了才送出。',sent:'查應徵進度,記下回音。',iv:'準備還在進行的面試。',
    techerr:'網址打不開或資料抓錯的卡。',rm:'移除的卡,隨時可以放回。',cfg:'履歷、附件,和找缺、填表的做法。'};
  (function(){var p=document.createElement('div'); p.id='pagehd'; var t=$('tabs'); t.parentNode.insertBefore(p,t.nextSibling);})();
  // 頁首:左邊分頁名加一句這頁要做什麼,右邊(.pg-act)放這一頁的主要動作(一張一張看那一條,renderApp 畫);
  // 只換字不重畫,數字更新時不會把右邊的動作洗掉。桌機頁頂另有麵包屑「組名 / 分頁名」(側欄已經有名字)
  function renderPageHd(){var p=$('pagehd'); if(!p)return;
    if(!p.firstChild)p.innerHTML='<div class="pg-tt"><h1 class="pg-t"></h1><p class="pg-d"></p></div><div class="pg-act" id="pg-act"></div>';
    p.querySelector('.pg-t').textContent=tabLabel(active); p.querySelector('.pg-d').textContent=PAGE_DESC[active]||'';
    var cr=$('crumb'); if(cr)cr.innerHTML=esc(TAB_GRP_T[TAB_GRP[active]]||'')+' <span class="crumb-s">/</span> <b>'+esc(tabLabel(active))+'</b>';}
  // 桌機:左邊一條側欄,三組各一個框(找工作、投遞流程、出錯了與已移除),設定在最底下。
  // 手機:頂端只放目前那一組的一排格子,底部固定三組導覽(找工作／投遞流程／出錯與設定),換組回到那組上次停的分頁。
  // 分頁籤一律在 #tabs 裡(別處拿 #tabs [data-tab] 找分頁籤),手機上別組的只是不顯示
  function renderTabs(){
    var c=counts(), h='', grp='', g0=TAB_GRP[active];
    if(g0&&LASTTAB[g0]!==active){LASTTAB[g0]=active; try{localStorage.setItem('jobsalvo.lasttab',JSON.stringify(LASTTAB));}catch(e){}}
    TABS.forEach(function(t){
      var key=t[0];
      if(TAB_GRP[key]!==grp){if(grp)h+='</div></div>'; grp=TAB_GRP[key];
        h+='<div class="tabgrp g-'+grp+'" role="group" aria-label="'+TAB_GRP_T[grp]+'"><span class="tabgrp-k">'+TAB_GRP_T[grp]+'</span><div class="tabbox">';}
      var cls='tab'+(active===key?(' on '+(key)):'');
      // 可投遞那一籤多帶一個 ⚠:答案庫裡還有幾條我推論的在等他確認。不另開分頁,比照客製工單的做法。
      var wn=(key==='ship')?ansTodo().length:0;
      // 準備履歷正在跑標沙漏
      var run=(key==='prep'&&PREP.running)?'<span class="ivn">'+ic('hourglass')+'</span>':'';
      // ⚠ 那個數字是常用答案、不是這一階的卡:看得到的字標「答案」,title、aria-label 寫全;很窄的手機寫短名(data-short,CSS 畫)
      var wt=wn?' · '+wn+' 條常用答案待你確認':'';
      h+='<button class="'+cls+'" data-tab="'+key+'"'+(active===key?' aria-current="page"':'')+' data-short="'+(TAB_SHORT[key]||t[2])+'" title="'+t[2]+wt+'" aria-label="'+t[2]+(key==='cfg'?'':' '+(c[key]||0))+wt+'"><span class="tico">'+ic(t[1])+'</span>'+
         '<span class="tlbl">'+t[2]+'</span>'+(key==='cfg'?'':'<span class="cnt">'+
         (wn?'<span class="warnn">'+wn+' 答案</span>':'')+'<span class="n'+(key==='techerr'&&c[key]?' hot':'')+'">'+(c[key]||0)+'</span>'+run+'</span>')+'</button>';
    });
    h+='</div></div>';
    // 底部徽章:投遞流程寫常用答案待確認的條數(跟可以投了那一籤同一個數),出錯與設定寫出錯了的張數
    var bn=['find','flow','misc'].map(function(g){var n=g==='flow'?ansTodo().length:g==='misc'?(c.techerr||0):0, on=g0===g;
      return '<button type="button" class="bn-b'+(on?' on':'')+'" data-botgrp="'+g+'"'+(on?' aria-current="true"':'')+
        ' aria-label="'+TAB_GRP_T[g]+(n?(g==='flow'?','+n+' 條常用答案待確認':','+n+' 張出錯了'):'')+'">'+
        '<span class="bn-i">'+ic(TAB_GRP_IC[g])+(n?'<span class="bn-n">'+n+'</span>':'')+'</span><span class="bn-l">'+TAB_GRP_T[g]+'</span></button>';}).join('');
    $('tabs').innerHTML='<div class="side-brand">'+MARK+'<span class="side-name">'+LOGO+'</span>'+
      '<button type="button" class="side-tog" data-sidetog="1" aria-expanded="'+!SIDEOFF+'" aria-label="'+(SIDEOFF?'展開側欄':'收起側欄')+'">'+ic('panel-left')+'</button></div>'+
      '<nav class="tabnav" aria-label="分頁">'+h+'</nav><nav class="botnav" aria-label="分頁群組">'+bn+'</nav>';
    renderPageHd();
  }
  // 標籤顏色照設定裡的順序輪流用四種,同一個標籤永遠同一色。
  function _tagCls(x){for(var i=0;i<TAGS.length;i++)if(TAGS[i].name===x)return 'c'+(i%4);return 'c3';}
  function _tagHTML(j){var t=tagsOf(j);if(!t.length)return '';return '<div class="tags">'+t.map(function(x){return '<span class="tag t-'+_tagCls(x)+(activeFacet===x?' on':'')+'" data-f="'+esc(x)+'">'+esc(x)+'</span>';}).join('')+'</div>';}
  // 從 agent 寫的門檻整段裡,機械抽出年資/學歷/語言做成徽章。抽不到就沒有,絕不推測。
  var BAR_PATS=[
    [/(\d+)\s*年以上/, function(m){return m[1]+'+ 年';}],
    [/(\d+)\s*[-~到]\s*(\d+)\s*年/, function(m){return m[1]+'-'+m[2]+' 年';}],
    [/(\d+)\+?\s*(?:years?|yrs?)/i, function(m){return m[1]+'+ 年';}],
    [/經[歷驗]不拘|不限年資|無年資|entry.?level|new ?grad|應屆/i, function(){return '不限年資';}],
    // 「大學或碩士」「學士以上,碩士佳」:大學就收,不是要碩士。有寫大學/學士就只標大學以上
    [/碩士以上|碩士|master'?s|\bMSc\b|\bPhD\b|博士/i, function(m,bar){return /大學|學士|bachelor/i.test(bar)?'':/博士|PhD/i.test(m[0])?'要博士':'要碩士';}],
    [/大學以上|學士|bachelor'?s/i, function(){return '大學以上';}],
    [/學歷不拘|不限學歷/, function(){return '學歷不拘';}],
    [/英文[^,;。]{0,6}(流利|精通|母語|商務)|fluent english|english.{0,10}(required|proficien)/i, function(){return '英文要好';}]
  ];
  function barChips(bar){
    if(!bar)return '';
    var out=[],seen={};
    BAR_PATS.forEach(function(p){
      var m=String(bar).match(p[0]); if(!m)return;
      var t=p[1](m,String(bar)); if(!t||seen[t])return; seen[t]=1;
      var cls=/博士|碩士|英文/.test(t)?'barchip hard':'barchip';
      out.push('<span class="'+cls+'">'+esc(t)+'</span>');
    });
    return out.length?'<span class="barchips">'+out.join('')+'</span>':'';
  }
  // 104 那種固定順序的一行事實:地點｜年資學歷｜薪資。每張卡位置都一樣,用掃的不用讀的。
  // 地點常常是整串地址(月球市示範路0號…),看板只需要到市或區。
  function shortLoc(x){
    x=String(x).trim();
    var m=x.match(/^[^,;，、]{0,4}?[縣市][^,;，、]{0,3}?區/)||x.match(/^[^,;，、]{0,6}?[縣市]/);
    if(m)return m[0];
    return x;
  }
  // 「更多條件」用的分類:agent 看頁面判的,附它引的那一段(對不上的也照列)。舊卡沒有這份,不畫
  function facetsHTML(j){var c=j.facet_cites; if(!c)return '';
    var rows=FILTERS.filter(function(f){return c[f.k];}).map(function(f){return [f.l,f.get(j)[0]||'',c[f.k]];});
    return '<div class="srcwhy">'+fold('facet:'+j.id,srcTag('agent 判斷')+' '+(rows.map(function(x){return esc(x[1]);}).filter(Boolean).join(' · ')||'篩選用的分類沒核對到'),
      rows.map(function(x){return '<div><strong>'+x[0]+(x[1]?' '+esc(x[1]):'')+' '+(claimTag(x[2])||'')+'</strong>'+
        (claimFact(x[2])?'<div>頁面原文：'+esc(x[2].raw)+'</div>':claimBody(x[2]))+'</div>';}).join(''))+'</div>';}
  function summaryMark(j,key,value){
    return value&&!_EMPTY.test(String(value).trim())?claimTag(claimOf(j,key)):'';
  }
  function factsLine(j){
    var s=j.sum||{},b=[];
    function ok(x){return x&&!_EMPTY.test(String(x).trim());}
    function cut(x,n){x=String(x);return x.length>n?x.slice(0,n)+'…':x;}
    function fact(key,html){return '<span class="fact">'+html+summaryMark(j,key,s[key])+'</span>';}
    if(ok(s.loc))b.push(fact('loc',ic('map-pin')+'<span class="fact-t">'+esc(shortLoc(s.loc))+'</span>'));
    if(ok(s.bar)){var ch=claimFact(claimOf(j,'bar'))?barChips(s.bar):'';
      b.push(fact('bar',ch||'<span class="fact-t">'+esc(s.bar)+'</span>'));}
    if(ok(s.salary))b.push(fact('salary',ic('banknote')+'<span class="fact-t">'+esc(s.salary)+'</span>'));
    if(ok(s.deadline))b.push(fact('deadline',ic('hourglass')+esc(cut(s.deadline,24))));
    var rk=riskBadge(j); if(rk)b.push(rk);
    return b.length?'<div class="facts">'+b.join('')+'</div>':'';
  }
  // 待你決定、正在準備:「為什麼適合你」是這一階做決定的依據,攤在標題下面(兩行,點一下看全文)。
  function fitLineHTML(j){var s=j.sum||{};
    if(!s.fit||_EMPTY.test(String(s.fit).trim()))return '';
    return '<div class="fitline"><span class="fitline-k">為什麼適合你'+(s.by?'('+esc(s.by)+')':'')+summaryMark(j,'fit',s.fit)+'</span><span class="srv clamp c2" title="點一下看全文">'+esc(s.fit)+'</span></div>';}
  // 卡上一段摘要都沒有的原因(#629):進看板的卡都已經讀過、判斷過,不會等一下才出現
  function noSumWhy(j){var v=(j.src||{}).verification, s=j.sum;
    if(!s||[s.fit,s.co,s.bar,s.ammo].some(function(x){return x!=null&&String(x).trim()&&!_EMPTY.test(String(x).trim());}))return '';
    if(!v)return '這張卡沒有工作內容摘要';
    var page=(v.marks||[]).filter(function(m){return m&&(m.code==='PAGE_UNREADABLE'||m.code==='PAGE_NO_TEXT');})[0];
    if(page)return page.code==='PAGE_NO_TEXT'?'程式讀不出這個職缺頁的字，所以沒有摘要':'程式讀不到這個職缺頁，所以沒有摘要';
    return v.report_issue&&v.report_issue.text?'沒有摘要：'+v.report_issue.text:'agent 讀了職缺頁，沒有寫摘要';}
  function _sumHTML(j,noFit){var s=j.sum;
    if(!s){return '<div class="ammo"><span class="k">彈藥</span>'+inl(j.ammo)+'</div><p class="note">'+inl(j.note)+'</p>';}
    function nil(x){return x==null||!String(x).trim()||_EMPTY.test(String(x).trim());}
    // 沒資料的欄位照樣留著(每張卡同一個位置),值淡成灰字;整段都沒有就只寫一行,不要連印四次「無」
    if([noFit?'':s.fit,s.co,s.bar,s.ammo].every(nil)){var why=noSumWhy(j); return why?'<p class="note nosum">'+esc(why)+'。點職稱看原頁。</p>':'';}
    function val(x,cls){return nil(x)?'<span class="srv nil">'+esc(x==null||!String(x).trim()?'無':x)+'</span>'
      :'<span class="srv '+cls+'" title="點一下看全文">'+esc(x)+'</span>';}
    // 來源小標籤排在欄名下面:掛在值後面會佔掉一欄,手機上值只剩半欄寬
    function srk(l,x,key){return '<span class="srk">'+l+summaryMark(j,key,x)+'</span>';}
    // 每一段都先收兩三行:一張卡攤開五段全文,手機上一張就是一整屏。點一下看全文。
    function rowc(l,x,key){return '<div class="sr">'+srk(l,x,key)+val(x,'clamp c2')+'</div>';}
    // 摘要是 agent 讀 JD 寫的(找缺的判斷):標明是 agent 判斷,不是程式核對過的事實
    return '<div class="sum">'+(s.by?'<div class="sr"><span class="srk">'+ic('bot')+'</span><span class="srv">以下是 agent 讀 JD 寫的摘要('+esc(s.by)+')</span></div>':'')+
      (noFit?'':'<div class="sr fitrow">'+srk('為什麼適合你',s.fit,'fit')+val(s.fit,'clamp')+'</div>')+
      rowc('公司在做什麼',s.co,'co')+
      // 地點/薪/死線已經在上面那行事實講過(factsLine),這裡不再重複一次。
      rowc('門檻',s.bar,'bar')+rowc('彈藥',s.ammo,'ammo')+
    '</div>';}
  // 履歷用文字顯示(不是頁圖):多份履歷只差動機這一行,存多張全頁圖是浪費——
  // 30 缺會變 28MB,他手機載不動。文字四份共 17KB,而且在手機上可選取、會換行。
  function openResume(id,variant){var j=jobOf(id);
    if(!j)return;
    var html=null,pages=null;
    var pick=pickOf(j); if(!pick)return;
    var file=cardFile(j,'resume',pick.variant,pick.lang);
    if(file&&file.kind==='custom'){previewPage(file.url); return;}
    if(file&&file.preview){previewPage(file.url); return;}
    if(file)return;
    var rz=j.resume||{}, key=pick.lang+'-'+pick.variant;
    var selected=rz.variants&&rz.variants[key];
    var nested=selected&&(selected.html||selected.html_lazy||(selected.pages&&selected.pages.length)||selected.pages_n);
    var vv=nested?selected:rz, lazyKey=nested?key:'__top__';
    html=vv.html||null; pages=vv.pages||null;
    // 伺服器送頁面時把履歷預覽抽掉了(board_server.lean_jobs),只留記號:點開這一下才去拿
    if(!html&&!(pages&&pages.length)&&(vv.html_lazy||vv.pages_n)){
      if(openResume._busy)return; openResume._busy=true;
      fetch('/api/resume?u='+encodeURIComponent(id)+'&v='+encodeURIComponent(lazyKey)).then(function(r){if(!r.ok)throw new Error('http '+r.status);return r.json();})
        .then(function(preview){openResume._busy=false;
          var rz2=j.resume=j.resume||{}; rz2.variants=rz2.variants||{};
          if(lazyKey==='__top__')Object.assign(rz2,preview);
          else rz2.variants[key]=Object.assign({},rz2.variants[key]||{},preview);
          var got=lazyKey==='__top__'?rz2:rz2.variants[key];
          if(got.html||(got.pages&&got.pages.length))openResume(id,variant); else snack('這份履歷預覽讀不到:到設定頁「你的履歷」重新上傳這一份再試');})
        .catch(function(){openResume._busy=false; snack('履歷預覽載不下來,等一下再按一次');});
      return;
    }
    if(!html&&(!pages||!pages.length))return;
    var head='<button class="rzm-x" type="button">'+ic('x')+' 關閉</button>';
    var body;
    if(html){var A=D.rz||{};
      body='<div class="rzm-doc"><style>'+(A.css||'')+'</style>'+
           html+'</div>';}
    else body='<p class="rzm-hint on">點頁面可放大／縮小</p>'+
              pages.map(function(p){return '<img class="rzm-pg" src="'+escA(p)+'" alt="履歷頁">';}).join('');
    modal('<div class="rzm-box">'+head+body+'</div>','');}
  // 看板自己的檔(履歷、附件、客製版)一律在看板裡彈窗看,不另開分頁、不下載:卡片、設定頁、附件都走這一個。
  // 來源檔給的是預覽圖(/api/source-preview),還沒產出時伺服器回 404,不要留一張破圖;其他是檔案本身(PDF)。
  function previewPage(url){
    if(!/^\/api\/source-preview\?/.test(url)){
      modal('<div class="rzm-box"><button class="rzm-x" type="button">'+ic('x')+' 關閉</button>'+
        '<iframe class="rzm-pdf" src="'+escA(url)+'" title="檔案預覽"></iframe></div>','');
      return;}
    modal('<div class="rzm-box"><button class="rzm-x" type="button">'+ic('x')+' 關閉</button>'+
      '<img class="rzm-pg" src="'+escA(url)+'" alt="原檔預覽"></div>','');
    var im=document.querySelector('#rzmodal .rzm-pg');
    if(im)im.onerror=function(){closeModal(); snack('這份還沒有 PDF 預覽');};}
  // 全螢幕檢視(履歷、大字讀稿)共用這一個:點外面或 ✕ 關掉、Esc 關掉、開著時背景不跟著捲。
  // 對話框語意:讀屏宣告它是對話框、標題是什麼;打開時焦點進來(opts.focus 指定,不然第一顆按鈕),Tab 不跑到背景,關掉後焦點回原處。
  // opts.role 'alertdialog' 給要他做決定的(離開設定頁)
  var _modalBack=null;
  function modal(inner,cls,opts){
    opts=opts||{};
    var ov=document.getElementById('rzmodal');
    if(!ov){ov=document.createElement('div');ov.id='rzmodal';document.body.appendChild(ov);
      ov.addEventListener('click',function(e){
        if(e.target===ov||e.target.classList.contains('rzm-x')){closeModal();return;}
        // 頁圖是整頁的,在手機上被壓成 5px 的字。點一下切原寸,再點一下切回來。
        if(e.target.classList.contains('rzm-pg')){ov.classList.toggle('zoom');ov.scrollLeft=0;}});}
    if(ov.style.display!=='flex')_modalBack=document.activeElement;
    ov.className=cls||''; ov.innerHTML=inner;
    var hd=ov.querySelector('h1,h2,h3');
    ov.setAttribute('role',opts.role||'dialog'); ov.setAttribute('aria-modal','true');
    if(hd){hd.id=hd.id||'rzmodal-t'; ov.setAttribute('aria-labelledby',hd.id); ov.removeAttribute('aria-label');}
    else{ov.removeAttribute('aria-labelledby'); ov.setAttribute('aria-label',opts.label||'檢視');}
    ov.scrollTop=0; ov.style.display='flex'; document.body.classList.add('modal-open');
    var f=(opts.focus&&ov.querySelector(opts.focus))||ov.querySelector('button,[href],textarea,input,select');
    if(f)f.focus({preventScroll:true});}
  function closeModal(){var ov=document.getElementById('rzmodal'); if(!ov)return;
    var was=ov.style.display==='flex';
    ov.style.display='none'; ov.classList.remove('zoom'); document.body.classList.remove('modal-open'); rdStop();
    if(was&&_modalBack&&_modalBack.isConnected&&_modalBack.focus)_modalBack.focus({preventScroll:true});
    _modalBack=null;
    if(_resumePromptCancel){var cancel=_resumePromptCancel;_resumePromptCancel=null;cancel();}}
  // 對話框開著時 Tab 在框裡繞,不跑到背景
  document.addEventListener('keydown',function(e){
    var ov=document.getElementById('rzmodal'); if(e.key!=='Tab'||!ov||ov.style.display!=='flex')return;
    var fs=[].filter.call(ov.querySelectorAll('button,[href],textarea,input,select,[tabindex]:not([tabindex="-1"])'),function(x){return !x.disabled&&x.offsetParent!==null;});
    if(!fs.length)return;
    var a=document.activeElement, i=fs.indexOf(a);
    if(e.shiftKey&&(i<=0)){e.preventDefault(); fs[fs.length-1].focus();}
    else if(!e.shiftKey&&(i<0||i===fs.length-1)){e.preventDefault(); fs[0].focus();}});
  // 管線階段控制:一步一步走,只給「下一步／退回」,不會誤點掉出去。
  // prep→ready 不用手動:履歷一產出,收尾就自動把這輪的卡推到「待你決定」(有履歷就該他決定了)。
  // 還停在 prep 又有履歷的,是他刻意拉回來磨的,只顯示狀態、不自動再推。ready→ship→sent 他手動點。
  var _curId=null;
  // 「⋯」:罕用和破壞性的動作收在這裡,不攤在平面上。
  // 版面的三條規矩:一列只有一個主動作;罕用與破壞性一律進 ⋯;位置固定。
  // 以前一張卡上八顆一樣大的按鈕,他最常按的心情跟「移除」長得一樣重,按錯的代價差很多。
  // 選單就放在自己這張卡/這家公司的 DOM 裡,所以既有的處理器(靠 closest('article'))原封不動。
  function moreHTML(inner,label){
    if(!inner)return '';
    return '<span class="more"><button class="more-b" type="button" data-omore="1" aria-label="'+escA(label||'其他動作')+'">⋯</button>'+
           '<span class="more-m" hidden>'+inner+'</span></span>';
  }
  // 還沒進流程的卡也能直接記「我已在外部送出」:展開後挑履歷和語言(要記寄出的是哪一份),再按同名按鈕
  // 沒挑履歷就按不得:要記寄出的是哪一份(後台也擋,這裡先灰掉並寫原因,不叫他按了才被拒絕)
  function sentBtnHTML(j,title){
    var ok=!!pickOf(j), r=shipOf(j)||{};
    // 按不得的原因直接寫在鈕裡第二行(手機沒有滑鼠提示)。寫在鈕外面會自己佔一排,把同一列的「退回」擠到下一行,每張卡高一截
    return '<button class="stage-b" data-adv="sent" type="button"'+(ok?' title="'+escA(title)+'"':' disabled')+'>'+ic('send')+' 我已在外部送出'+
      (ok?'':'<span class="stage-why">先指定履歷和語言</span>')+'</button>';
  }
  function sentFoldHTML(j){
    var r=shipOf(j); if(!r)return '';
    var p=pickOf(j);
    return fold('sentnow:'+j.id,ic('send')+' 我已在外部送出','<div class="vd">'+picksHTML(j,r,p)+
      (p?'':'<div class="vd-problem">'+ic('triangle-alert')+' '+esc(r.problem||'還沒挑履歷')+'</div>')+
      '<div class="vd-row">'+sentBtnHTML(j,'')+'</div></div>',{cls:'sentnow',attr:FOLD['sentnow:'+j.id]?'':' hidden'});
  }
  // 這張的履歷產出來了沒(準備履歷那一階:卡上的「履歷已產出」、頁首「幾張還沒準備」同一個判斷)
  function rzBuilt(j){var v=(j&&j.resume&&j.resume.variants)||null;
    return !!v&&Object.keys(v).some(function(k){var x=v[k]; return x&&(x.html||x.html_lazy||(x.pages&&x.pages.length)||x.pages_n);});}
  // 結果那一排(已投出卡上)
  function ocBtnHTML(o,s){return '<button class="oc-b'+(o[0]===s?' on':'')+(OC_END[o[0]]?' end':'')+'" data-oc="'+o[0]+'" type="button">'+
    ic(o[1])+' '+(o[0]==='ghost'&&s!=='ghost'?'當作沒下文':o[2])+'</button>';}
  // 六種全攤開會在卡上折成兩排;平常改的是面試中、Offer、沒錄取,這三種加上現在記的那種攤開,其他收進 ⋯(跟面試準備那一排同一套)
  function ocChipsHTML(f){var s=f.oc||'', top=OC.filter(function(o){return o[0]===s||['iv','offer','rej'].indexOf(o[0])>=0;});
    return '<span class="oc-row"><span class="oc-k">結果</span>'+top.map(function(o){return ocBtnHTML(o,s);}).join('')+
      moreHTML(OC.filter(function(o){return top.indexOf(o)<0;}).map(function(o){return ocBtnHTML(o,s);}).join(''),'其他結果')+'</span>';}
  // 面試準備「面完了,記結果」那幾場:面完最常見的三種攤開,一列放得下;還沒記時一顆都不亮,記了哪個就亮哪個。
  // 「面試中」本來就是,按了不會變:換成「有下一關」,打開記下一輪時間的視窗(那一場就回到還沒面的那一段)。
  // 名單也收 Offer 的卡(記了 Offer 不離開清單):這時「面試中」收進 ⋯,才改得回去。
  // 沒下文、我不去了、退回等回音少見,收進 ⋯
  function ivOcHTML(id){var by={}, s=(FB[id]||{}).oc||''; OC.forEach(function(o){by[o[0]]=o;});
    return '<span class="oc-row"><button class="oc-b" type="button" data-ivround="'+escA(id)+'" data-ivat="">'+ic('calendar')+' 有下一關</button>'+
      ocBtnHTML(by.offer,s)+ocBtnHTML(by.rej,s)+moreHTML((s==='offer'?ocBtnHTML(by.iv,s):'')+ocBtnHTML(by.ghost,s)+ocBtnHTML(by.wd,s)+ocBtnHTML(by[''],s),'其他結果')+'</span>';}
  function stageRowHTML(ap,j){
    if(ap==='prep'){
      var _hasRz=rzBuilt(j);
      // 有履歷卻停在這一階 = 他刻意拉回來磨的,給一顆明確的出口讓他自己放行。
      // 沒履歷的則要講清楚「不會自己跑」,免得他以為背景有人在做。
      // 上一輪沒產出的原因(抓不到 JD、標題對不上…):卡還在準備區,原因寫在這裡,要不要丟由他決定。
      var _pn=(j&&j.prep_note)?'<span class="stage-blocked">'+ic('triangle-alert')+' 上一輪沒產出：'+esc(j.prep_note)+'</span>':'';
      return actRow(_pn+(_hasRz
          ? '<span class="stage-ok">'+ic('circle-check')+' 履歷已產出</span><button class="stage-b adv" data-adv="ready" type="button">'+(FLOW.auto_advance?ic('rocket')+' 送去驗收,過了自動進「可以投了」 '+ic('arrow-right'):ic('scale')+' 送去「待你決定」 '+ic('arrow-right'))+'</button>'
          // 卡上履歷那一格已經寫了「還沒挑履歷 · 等產履歷」:同一件事不在這裡再講一次;什麼時候開始只寫在這一頁最上面
          : (j&&shipOf(j)&&!pickOf(j)?''
             :PREP.running?'<span class="stage-wait">'+ic('hourglass')+' 正在準備履歷</span>'
             :(j&&autoDo(j.id)==='prep'?'<span class="stage-wait">'+ic('hourglass')+' '+esc(nextOf(j.id).auto.line)+'</span>'
               :'<span class="stage-wait">'+ic('hourglass')+' 等產履歷</span>')))+
        '<button class="stage-b back" data-back="" type="button" title="不準備了:卡回到你表態的那一頁,可以復原">'+ic('arrow-left')+' 退出流程,回「'+esc(tabLabel(sentOf(_curId)||'none'))+'」</button>',
        // 外部送出每一階都在 ⋯(#643)
        {more:sentBtnHTML(j,'已經在外部投了:挑好上面的履歷和語言,按這顆就記成已投出'),one:'prep|'+_curId});
    }
    // 掃履歷當下最常發現的就是「這個缺已經關了/這個 URL 指到別的缺」。原本技術錯誤鈕
  // 藏在「詳細」那個收起來的區塊裡,看履歷時按不到,所以直接放到階段列上。
  // 按下去跟 cut_tailor 的關站閘門同一個動作:標技術錯誤 + 清掉階段(不然有 app 就還算在
  // 管線裡,照階段顯示,不會進技術錯誤區),客製旗標一起收掉。
  function errBtnHTML(){return active==='techerr'?'':'<button class="stage-b err" data-err="1" type="button" title="連結壞了或指到別的缺">'+ic('wrench')+' 標成出錯了</button>';}
  // 已投遞那一行後面接現在的結果;還在等的講等了幾天,他才判斷得了要不要記成沒下文。
  function ocStatusHTML(f){
    var a=f.oc_at||{}, s=f.oc||'', how=reachedIv(f)?'（面試後）':'';
    if(!s){var d=daysSince(f.sent_at); return d===null?'':'<span class="oc-st">　· 等了 '+d+' 天</span>';}
    if(s==='iv')return '<span class="oc-st iv">　· '+ic('messages-square')+' '+mmdd(a.iv)+' 開始面試</span>';
    if(s==='offer')return '<span class="oc-st offer">　· '+ic('party-popper')+' '+mmdd(a.offer)+' 拿到 offer</span>';
    if(s==='rej')return '<span class="oc-st end">　· '+ic('x')+' '+mmdd(a.rej)+' 沒錄取'+how+'</span>';
    if(s==='ghost')return '<span class="oc-st end">　· '+ic('bell-off')+' '+mmdd(a.ghost)+((f.oc_auto||{}).s==='ghost'?' 查過沒回音,記成沒下文':' 你自己記成沒下文')+'</span>';
    if(s==='wd')return '<span class="oc-st end">　· '+ic('undo-2')+' '+mmdd(a.wd)+' 我不去了'+how+'</span>';
    return '';
  }
  // 移除:除了已投遞(投都投了,留著當紀錄),每一階段都給。按了收進「🗑 已移除」,可以再放回來。
  function rmBtnHTML(){return '<button class="stage-b rm" data-rm="1" type="button" title="從看板收走,之後在「已移除」可以放回來">'+ic('trash-2')+' 移除</button>';}
  // 每張卡的動作列都用這個組:左邊是這一階要做的事,右邊固定是「有問題/移除」。
  // 「找類似這張的」:他看 JD 看到有趣的當場點,加進「指名要找的」清單,之後一起跑。
  function seedBtnHTML(id){
    return '<button class="stage-b seedb" data-seed="'+escA(id)+'" type="button"'+
      ' title="把這張加進「指名要找的」;到最上面「找新職缺」一起跑,找類似這張、適合你的缺">'+ic('search')+' 找類似的</button>';
  }
  // 「🗂 改類別」:關鍵字分錯的,使用者在這裡直接指定;選「照關鍵字」就拿掉指定。
  function catBtnHTML(){
    return '<span class="catpick"><button class="stage-b" data-catopen="1" type="button">'+ic('folder')+' 改類別</button>'+
      '<span class="catpick-m" hidden>'+catOrder.map(function(c){return '<button class="stage-b" data-catpick="'+escA(c)+'" type="button">'+
      esc((catIcon[c]||'')+' '+c)+'</button>';}).join('')+'<button class="stage-b" data-catpick="" type="button">↺ 照關鍵字</button></span></span>';
  }
  function actRow(left,opts){
    opts=opts||{};
    // 主動作留在原位,其餘(找類似的、有問題、移除)收進 ⋯
    var rare=(opts.more||'')+(opts.one?'<button class="stage-b" type="button" data-runone="'+escA(opts.one)+'">'+
      {prep:ic('play')+' 只準備這張',apply:ic('play')+' 只讓 '+AGENT+' 填這張',replies:ic('mail')+' 只查這張的應徵進度'}[opts.one.split('|')[0]]+'</button>':'')+
      (opts.seed?seedBtnHTML(opts.seed):'')+catBtnHTML()+(opts.noErr?'':errBtnHTML())+(opts.noRm?'':rmBtnHTML());
    // 開頭是狀態文字的那幾階:文字自己佔一行,按鈕接在下一行。不然手機上左右兩邊
    // 互相擠,狀態句會被壓成一條 4 行的細長柱。
    var lc='sr-l'+(/^<span class="stage-(wait|ok|done|blocked)/.test(left)?' flow':'');
    // 左邊沒有東西(主按鈕在代投那一塊):⋯ 跟「詳細」同一行,不自己空一排(cardHTML 的 fb-foot)
    if(!left&&!opts.sub)return rare?'<div class="stage-row solo"><span class="sr-r">'+moreHTML(rare)+'</span></div>':'';
    return '<div class="stage-row"><span class="'+lc+'">'+left+'</span>'+
           (rare?'<span class="sr-r">'+moreHTML(rare)+'</span>':'')+'</div>'+
           (opts.sub?'<div class="stage-row sub'+(opts.subCls?' '+opts.subCls:'')+'">'+opts.sub+'</div>':'');
  }
  function shipGateHTML(j){
    var why=shipBlocked(j);
    if(why)return '<span class="stage-blocked">'+ic('octagon-x')+' '+esc(why)+'</span>';
    // 自動推過一次、你又退回來的(或開自動之前就在這一階的),自動流程不會再推它:照實講,不要掛著「會自動進」
    return (autoDo(j.id)==='advance'?'<span class="stage-wait">'+ic('hourglass')+' '+esc(nextOf(j.id).auto.line)+'</span>'
                :(FLOW.auto_advance?'<span class="stage-wait">這張不會自動往下走(你退回來過,或開自動之前就在這),要投就按「可以投了」</span>':''))+
      '<button class="stage-b adv" data-adv="ship" type="button">'+ic('rocket')+' 可以投了 '+ic('arrow-right')+'</button>'+linkNoteHTML(j);
  }
  // 一個決定點、兩個出口:直接投(可投遞)或先客製。客製走完卡會回到這一階,
    // 讓他再看一次,所以客製不是另一個階段,是這一步的另一個出口。
    // 頁首問的是「送去可以投了,還是先客製」:兩個出口同一列、同樣看得到(客製不再是小字連結)
    // 一張卡第一層只有一個決定(#807 第 5 點):先客製、外部送出、退回收進 ⋯
    if(ap==='ready')return actRow(shipGateHTML(j),
      {more:'<button class="stage-b" type="button" data-cust-open="'+escA(j.id)+'" title="讓 '+escA(AGENT)+' 客製這份履歷,或上傳你自己的客製版">'+ic('pen-line')+' 先客製</button>'+
        sentBtnHTML(j,'已經在外部投了:挑好下面的履歷和語言,按這顆就記成已投出')+
        '<button class="stage-b back" data-back="prep" type="button">'+ic('arrow-left')+' 退回「準備履歷」</button>',
       sub:custPartHTML(j,true),subCls:'ghosts'});
    // 程式不會替他送出。這一顆只是「我已經在外部送出了」的紀錄,文案要講明白。
    // 以前要按兩次(先確認再生效);主流是按下去就生效、當場給復原(Gmail 寄信也是這樣),
    // 誤按只要點一下復原,不用每次都多按一下。
    // 這一階的主線是上面代投那一塊(填表 → 看頁面 → 核准送出);自己在外部投的紀錄是另一條路,用次要的樣子。
    // 第一層只有上面填表那一塊算出來的主按鈕(#807 第 5 點);填表的其他動作、外部送出、退回、要客製都在 ⋯
    if(ap==='ship')return actRow('',{more:(cardState(j).rest||'')+sentBtnHTML(j,'程式不會替你送出;這是你自己在外部送出後的紀錄')+
      '<button class="stage-b back" data-back="ready" type="button">'+ic('arrow-left')+' 退回「待你決定」</button>'+
      '<button class="cust-b ask" type="button" data-cust-open="'+escA(j.id)+'">'+ic('pen-line')+' 要客製 / 上傳自己的客製版</button>',
      sub:triesHTML(FB[_curId])+custPartHTML(j,true),one:'apply|'+_curId});
    if(ap==='sent'){var sf=FB[_curId]||{}, at=sf.sent_at||'';
      var submitted=((sf.apply||{}).sent)||{};
      // 確認頁在另一個主機:送出狀態採 agent 的判讀,卡片要把這個來源顯示出來(#591 US16)。
      var submittedByAgent=submitted.host_note
        ?'<span class="ev-weak">'+ic('triangle-alert')+' agent 說已送出,程式沒證實：'+esc(submitted.host_note)+'</span>':'';
      // 證據只有一種的要標出來:已投遞不等於「外面也對得上」。ev 是查證後留下的說明,
        // 有值就代表這張只有送出頁的證據(沒有確認信或應徵紀錄之類的第二個來源)。
      var ev=sf.ev||'';
      return actRow('<span class="stage-done">'+ic('send')+' 已投出'+(at?'　'+esc(mmdd(String(at).slice(0,10))):'')+ocStatusHTML(sf)+'</span>'+
        submittedByAgent+
        (ev?'<span class="ev-weak" title="'+esc(ev)+'">'+ic('triangle-alert')+' 只有送出頁證據</span>':'')+
        // 在面試、或題庫裡有這家的專屬題:給一顆直接去準備那一家
        (onTab(_curId,'iv')?'<button class="stage-b adv" data-ivgo="'+escA(_curId)+'" type="button">'+ic('mic')+' 準備面試('+ivQsOf(_curId).length+' 題) '+ic('arrow-right')+'</button>':'')+
        // 有結果(面試、offer、沒錄取…)的就是真的投出去了,不給「退回」:一按結果跟日期全清。沒錄取、沒下文的給「再投一次」。
        // 還在等回音的:agent 親手送出、看到過已收到申請頁的給「沒送成」(先跳確認,證據收進投遞歷史);
        // 你在外部送出、平台對帳進來的給「退回」。給哪一顆照投遞狀態表(guard 看證據來源)
        (AGAIN_OC[sf.oc]?'<button class="stage-b adv" data-again="1" type="button" title="上一次的紀錄留在歷史裡,這張回到「可以投了」、用現在的履歷重填">'+ic('repeat')+' 再投一次</button>':''),
        // 第一層的決定是結果那一排(#807 第 5 點):沒送成、退回這種罕用的收進 ⋯
        // 表單還沒鎖時上面照畫填表那一塊(formLineHTML),它的其他動作也放這個 ⋯
        {more:((formOf(j)&&!formOf(j).lock&&cardState(j).rest)||'')+(sf.oc?''
          :nextOf(_curId).back==='undo_sent'?'<button class="stage-b back" data-undosent="1" type="button" title="'+escA(AGENT)+' 當時看到了已收到申請的頁面;你查過其實沒送成,就按這裡:證據收進投遞歷史,這張回到「可以投了」重填">↩︎ 沒送成</button>'
          :nextOf(_curId).back==='back'?'<button class="stage-b back" data-back="ship" type="button" title="其實沒投成:回到「可以投了」重來,之前的確認送出也作廢">'+ic('arrow-left')+' 退回「可以投了」</button>':''),
         noErr:true,noRm:true,one:['rej','wd'].indexOf(sf.oc||'')<0?'replies|'+_curId:'',sub:triesHTML(sf)+ocChipsHTML(sf)+replyLineHTML(_curId,sf)});}
    // 「🔧 出錯了」:標的時候(閘門或他自己按)原本的心情、階段另存在 s0、app0,給一顆照原樣放回去
    var _tf=FB[_curId]||{};
    if(_tf.s==='techerr')return actRow('<button class="stage-b adv" data-errback="1" type="button" '+
      'title="不是出錯:回到標出錯了之前的樣子;頁面失效的標記也不算了(之後頁面真的打不開,會照樣報在待處理)">↩︎ 不是出錯,放回原處('+
      esc([MOOD_WORD[_tf.s0],_tf.app0&&tabLabel(_tf.app0)].filter(Boolean).join(' · ')||'新職缺')+')</button>'+
      '<button class="stage-b add" data-adv="prep" type="button">'+ic('file-pen-line')+' 送去準備履歷 '+ic('arrow-right')+'</button>',{seed:_curId,sub:errWhyHTML(j)});
    // 還沒進管線的卡(待評估、找工作區):他就是在這裡看 JD,「找類似的」放這裡最有用
    // 還沒表態(或不是喜歡、差一點)的卡,這張卡要先做的是表態:送去準備只畫成次要的描邊鈕,不搶表態的視覺重量
    // 還沒說喜歡或差一點:這張要先做的是表態,第一層只有表態那一排;送去準備、外部送出收進 ⋯(#807 第 5 點)
    var _pos=['like','grow'].indexOf(sentOf(_curId))>=0;
    var _prep='<button class="stage-b'+(_pos?' add':'')+'" data-adv="prep" type="button">'+ic('file-pen-line')+' 送去準備履歷 '+ic('arrow-right')+'</button>';
    var _sent='<button class="stage-b" data-sentopen="1" type="button">'+ic('send')+' 我已在外部送出…</button>';
    return actRow(_pos?_prep:'',{seed:_curId,more:(_pos?'':_prep)+_sent});
  }
  // 客製只在待你決定、可投遞出現(已投遞的投出去就定了);每份檔可用 agent 客製或直接上傳 PDF。
  // 每份檔獨立收下/退回,只有已收下的版本會替換可投遞夾裡原本那份。
  function custPartHTML(j,noAsk){
    var f=FB[j.id]||{}, docs=f.custom_docs||{}, delivery=(f.apply||{}).delivery||{},
      newCustomProfile=delivery.method==='platform_profile'&&delivery.profile_kind==='custom',
      cur=custCurrent(j),
      rows=Object.keys(docs).map(function(id){
      var x=docs[id]||{}, state=x.status||'', label={review:ic('hourglass')+' 等你看',accepted:ic('circle-check')+' 已收下',rework:'↻ 退回重寫',working:ic('hourglass')+' 正在客製',failed:ic('triangle-alert')+' 產出未通過'}[state]||'';
      // 收下之後原始檔換過(在設定頁重新上傳):這份客製版不會寄出去,寄的是新的原始檔。照實講,給重跑、上傳、改回
      if(custStale(j,id))label=ic('triangle-alert')+' 原始檔換過了,這份客製版不寄(現在寄原始檔);要的話重新客製或上傳新的';
      // 換了履歷、語言或附件之後留下的舊紀錄:不會寄出去、不擋這張,只給清掉(收下、退回、看差異都對不到現在的檔)
      // 同一份檔另一個語言的紀錄:換回那個語言會再用它,照實講是哪個語言的
      var kp=String(id).split(':'), otherLang=cur&&kp.length===3&&cur.some(function(c){return c.indexOf(kp[0]+':'+kp[1]+':')===0;});
      if(cur&&cur.indexOf(id)<0)return '<div class="cust-doc"><span class="cust-st">'+esc(x.name||id)+' · '+
        (otherLang?esc(langLabel(kp[2]))+' 的客製版:這張現在寄別的語言,換回 '+esc(langLabel(kp[2]))+' 會再用它':'這張現在不寄這份(換過履歷、語言或附件)')+'</span>'+
        '<button class="cust-b off" type="button" data-cust-action="clear" data-cust-orphan="1" data-cust-item="'+escA(id)+'" data-cust-url="'+escA(j.id)+'">清掉這筆紀錄</button></div>';
      var html='<div class="cust-doc"><span class="cust-st">'+esc(x.name||id)+' · '+label+'</span>'+
        (x.error||x.last_error?'<span class="cust-why">'+esc(x.error||x.last_error)+'</span>':'')+
        ((x.candidate_path||x.path)?'<button class="cust-b" type="button" data-cust-diff="'+escA(id)+'" data-cust-url="'+escA(j.id)+'">看原檔與客製版差異</button>':'');
      if(newCustomProfile&&id.indexOf('resume:')===0)html+='<span class="cust-why cust-route-reminder">agent 會在平台上另外開一份履歷。</span>';
      if(state==='review')html+='<textarea class="cust-feedback" rows="2" data-cust-feedback="'+escA(id)+'" data-cust-url="'+escA(j.id)+'" placeholder="哪裡不對？寫下要改什麼"></textarea>'+
        '<button class="cust-b" type="button" data-cust-action="accept" data-cust-item="'+escA(id)+'" data-cust-url="'+escA(j.id)+'">收下</button>'+
        '<button class="cust-b" type="button" data-cust-action="reject" data-cust-item="'+escA(id)+'" data-cust-url="'+escA(j.id)+'">退回重寫</button>';
      if(custStale(j,id))html+='<button class="cust-b" type="button" data-cust-open="'+escA(j.id)+'" data-cust-only="'+escA(id)+'">重新客製 / 上傳</button>';
      if(state==='accepted')html+='<button class="cust-b off" type="button" data-cust-action="clear" data-cust-item="'+escA(id)+'" data-cust-url="'+escA(j.id)+'">改回原始檔</button>';
      if(state==='rework'||state==='failed')html+='<button class="cust-b" type="button" data-cust-open="'+escA(j.id)+'" data-cust-only="'+escA(id)+'">重跑這份</button>';
      return html+'</div>';
    }).join('');
    var legacy=f.custom_file&&!Object.keys(docs).some(function(id){return id.indexOf('resume:')===0;});
    if(legacy)rows+='<div class="cust-doc"><span class="cust-st">'+ic('paperclip')+' 履歷已收下:'+esc(f.custom_file.split('/').pop())+'</span>'+
      '<button class="cust-b off" type="button" data-cust-action="clear" data-cust-item="resume:legacy" data-cust-url="'+escA(j.id)+'">改回原始檔</button></div>';
    if(noAsk)return rows?'<div class="cust-part">'+rows+'</div>':'';
    return '<div class="cust-part">'+rows+'<button class="cust-b ask" type="button" data-cust-open="'+escA(j.id)+'">'+ic('pen-line')+' 要客製 / 上傳自己的客製版</button></div>';
  }

  function sentBtnsHTML(sent,id){
    if(id&&removed(id))return '<div class="fb-btns"><button class="stage-b back" data-rm="0" type="button">↩︎ 放回看板</button></div>';
    return '<div class="fb-btns">'+
      '<button class="fb-b dislike'+(sent==='dislike'?' on':'')+'" data-s="dislike" type="button" title="'+escA(MOOD_HINT.dislike)+'">'+ic('thumbs-down')+' 不喜歡</button>'+
      '<button class="fb-b meh'+(sent==='meh'?' on':'')+'" data-s="meh" type="button" title="'+escA(MOOD_HINT.meh)+'">'+ic('meh')+' 普通</button>'+
      '<button class="fb-b grow'+(sent==='grow'?' on':'')+'" data-s="grow" type="button" title="'+escA(MOOD_HINT.grow)+'">'+ic('trending-up')+' 差一點</button>'+
      '<button class="fb-b like'+(sent==='like'?' on':'')+'" data-s="like" type="button" title="'+escA(MOOD_HINT.like)+'">'+ic('thumbs-up')+' 喜歡</button>'+
      '</div>';}   // 出錯了與移除一律走卡片右側那條(errBtnHTML/rmBtnHTML),不在心情列重複一顆
  // 管線階段用的一行事實:死線最要緊,地點和薪只給一眼。
  // _EMPTY:卡上已經存的舊摘要裡 agent 寫的佔位字(research.blank 同一組);新的摘要沒值就是空的
  var _EMPTY=/^(無|未明載|未公開|不公開|未提供|未列|查無|n\/a|none|-)([（(].*)?$/i;
  // 這張能不能進可投遞:不能就回原因,能就回空字串(後台的投遞前把關,下一步的 gate:客製還沒處理完、驗收還沒跑完、
  // 驗收沒過)。單張那顆按鈕和「全部變成可投遞」共用同一份,不要一邊擋一邊放行
  function shipBlocked(j){return nextOf(j.id).gate||'';}
  // 這張卡現在會寄的那幾份檔的客製紀錄 id(後台算的要寄的檔案)。
  // 換了履歷、語言或附件設定之後,舊的那筆紀錄留著(換回來還在),但它不會寄出去:不擋、也不能收下。
  // 算不出來(後台還沒給、選不出履歷)回 null = 每一筆都算:寧可多擋,不要放行。
  function custCurrent(j){
    var r=shipOf(j); if(!r||!r.resume_id||!(r.files||[]).length)return null;
    return r.files.map(function(f){return f.id;});
  }
  // 驗收的這一條還擋不擋(後台的下一步 holds:soft 不擋)
  function issueHolds(x){var k=JSON.stringify(x); return (nextOf(x.jid).holds||[]).some(function(h){return JSON.stringify(h)===k;});}
  // 還沒確認職缺還在不在:不擋,只在卡上提示一行。
  function linkNoteHTML(j){
    var st=D.status, n=((st&&st.issues)||[]).filter(function(x){return x.jid===j.id&&x.soft;});
    return n.length?'<span class="stage-note" title="'+escA(n.map(function(x){return x.msg;}).join('；'))+'">'+ic('info')+' 還沒確認職缺還在不在</span>':'';
  }
  // 「待你決定」整頁:通過驗收的一次全部推到可投遞。沒過驗收的一張都不動(那是機械檢查,不是他的判斷)。
  // 可能已經關了的(原頁打不開、掛超過半年、死線已過)也不一起推:agent 會去填可能早就關了的表,留給他一張一張看
  function readyPassList(){
    return onPage('ready').filter(function(j){return !shipBlocked(j)&&!isRisky(j);});
  }
  // 主數字是可以送的張數;其餘的合成一個開合(收在清單最後):可能已關、沒過驗收(照驗收的原句寫),一張一行
  function readyBarHTML(){
    var all=onPage('ready');
    if(!all.length)return '';
    var pass=readyPassList(), n=bulkN('ready',pass), R=readyHeld(), held=R.held;
    return '<div id="readybar" class="prepbar">'+
      '<button class="stage-b adv" type="button" data-readyall="1"'+(n?'':' disabled')+'>'+
        '送 <b class="bulk-n" data-bulkn="ready">'+n+'</b> 張去「可以投了」</button>'+
      (pass.length?bulkPvHTML('ready',pass,'通過投遞前驗收、也沒有可能已關訊號的。要先客製、或還想自己看一下的,取消勾選就留在「待你決定」,在卡上一張一張選「可以投了」或「先客製」。',
        function(j){return vdSumHTML(j);},bulkCos(pass)):'')+
      // 先不送的原因提前講一句;點了捲到清單末端那段說明並打開(說明只留那一份)
      (held.length?'<button class="todo-go held-go" type="button" data-heldgo="1">其餘 '+held.length+' 張先不送('+R.parts.join('、')+')</button>':'')+'</div>';
  }
  // 先不送的那幾張和原因計數:清單末端「先不送」那段和主按鈕旁那一句共用這一份
  function readyHeld(){
    var all=onPage('ready'), pass=readyPassList(), st=D.status||{};
    var held=all.filter(function(j){return pass.indexOf(j)<0;});
    var why=function(j){
      if(shipBlocked(j)){var x=(st.issues||[]).filter(function(x){return x.jid===j.id&&issueHolds(x);})[0]; return x?x.msg:'沒過驗收';}
      return '可能已關('+riskWhy(j)+')';};
    var nRisk=held.filter(function(j){return /^可能已關/.test(why(j));}).length, nBlk=held.length-nRisk;
    var soft=(st.issues||[]).filter(function(x){return x.stage==='ready'&&placeOf(x.jid)==='ready'&&x.soft;}).length;
    var parts=[nRisk?nRisk+' 張可能已關':'',nBlk?nBlk+' 張沒過驗收':''].filter(Boolean);
    return {held:held,why:why,soft:soft,parts:parts};
  }
  function readyHeldHTML(){
    var R=readyHeld(), held=R.held, why=R.why, soft=R.soft, parts=R.parts;
    // 打開分兩段:可能已關(只是推測:點卡名跳到那張卡,還開著就在卡上按「可以投了」照送)、驗收擋下的
    var li=function(j,em){return '<li><button class="todo-go" type="button" data-todogo="'+escA(j.id)+'">'+esc(cardName(j))+'</button>'+(em?'<em>'+esc(em)+'</em>':'')+'</li>';};
    var sec=function(t,list,extra,lead,em){return list.length?'<div class="held-sec"><div class="held-h"><span class="held-t">'+t+' <span class="n">'+list.length+'</span></span>'+(extra||'')+'</div>'+
      (lead?'<p class="held-d">'+lead+'</p>':'')+'<ul>'+list.map(function(j){return li(j,em?why(j).replace(/^可能已關\(|\)$/g,''):'');}).join('')+'</ul></div>':'';};
    var risky=held.filter(function(j){return /^可能已關/.test(why(j));}),
      other=held.filter(function(j){return risky.indexOf(j)<0;});
    return (held.length?fold('st:ready','<span><span class="sthd">'+held.length+' 張先不送</span>:'+parts.join('、')+
          (soft?'<span class="n">&nbsp;· 另有 '+soft+' 張還沒查,不影響</span>':'')+'</span>',
        sec('可能已關',risky,'','只是推測。還開著的,點名字到那張卡按「可以投了」照送。',true)+
        sec('沒過驗收',other,'','',true),
        {cls:'stbar stfold'}):'');
  }
  // 「範例雲端 ×3、月球工坊、範例科技 等」:批次按鈕旁先寫是哪幾家(照清單順序,前三家)
  function bulkCos(list){var g={},o=[]; list.forEach(function(j){var c=companyOf(j); if(!g[c]){g[c]=0;o.push(c);} g[c]++;});
    return o.slice(0,3).map(function(c){return esc(c)+(g[c]>1?' ×'+g[c]:'');}).join('、')+(o.length>3?' 等':'');}
  function readyAllToShip(){
    var pass=bulkPick('ready',readyPassList().map(function(j){return j.id;}));
    if(!pass.length){snack('沒有勾選、通過驗收的卡可以送'); return;}
    pressAll(pass.map(function(id){delete justMarked[id]; return [id,null,{app:'ship'}];}),
      function(n){return '已把 '+n+' 張送去「可以投了」';});
  }
  function cardHTML(j){
    var st=FB[j.id]||{}, sent=st.s||'', note=st.n||'', ap=st.app||'';
    var apbadge=ap?('<span class="app-badge '+ap+'">'+(STAGE_IC[ap]?ic(STAGE_IC[ap])+' ':'')+esc(tabLabel(ap))+'</span>'):'';
    // 這顆徽章一律畫出來,沒標就是空的。標下去只換裡面的字,不改版面:
    // 以前沒標不畫,一標就多一個元素,標題那一列重排,底下整排按鈕跟著跳 32px
    // (他的手指還停在原處,第二下就按到別的東西)。寬度固定,四種標籤都放得下。
    // 表態那一排攤在卡上時(還沒進流程、沒移除),亮著的那顆就是表態:徽章留著位置、不寫字,不講兩次
    var _say=sent&&(ap||removed(j.id));
    var badge='<span class="sent-badge'+(_say?' on '+sent:'')+'">'+
      (_say?(sent==='like'?ic('thumbs-up')+' 喜歡':sent==='meh'?ic('meh')+' 普通':sent==='grow'?ic('trending-up')+' 差一點':sent==='techerr'?ic('wrench')+' 出錯了':ic('thumbs-down')+' 不喜歡'):'')+'</span>';
    // Teal/Huntr 都把「職缺會被下架」當核心賣點。我們本來就把 JD 摘要留在 card-summaries,
    // 但卡片上沒講,他可能以為連結掛了資料就沒了。
    var dead=isDead(j)?'<span class="deadtag" title="原始職缺頁打不開了,但這張卡的摘要與門檻是當時抓下來留存的">'+ic('triangle-alert')+' 原頁失效（本卡內容已留存）</span>':'';
    _curId=j.id;
    // 標題整行就是「去看這個職缺」:一整條可點,行尾補一個 ↗ 當提示。
    function headHTML(withStage,extra){
      var h3='<h3>'+jdTitleHTML(j)+dead+'</h3>';
      return '<div class="card-top">'+h3+badge+(withStage?apbadge:'')+openedBadge(j)+crowdBadge(j)+termsBadge(j)+addedBadge(j)+(extra||'')+'</div>';}
    var chan='<span class="pill '+pill(j.chan)+'">'+esc(j.chan)+'</span>';
    // 普通跟差一點差在哪,手機上看不到按鈕的說明:原因欄的提示字直接寫(選了哪一種就寫那一種的意思)
    var _mh=function(k){return MOOD_WORD[k]+':'+MOOD_HINT[k].split('(')[0];};
    var note_t='<textarea class="fb-t'+(sent||note?'':' idle')+'" rows="1" placeholder="'+escA('原因(選填)· '+(MOOD_WORD[sent]?_mh(sent):_mh('meh')+' · '+_mh('grow')))+'">'+esc(note)+'</textarea>';
    // 履歷回饋:這份履歷哪裡不對。跟上面那格分開,因為那格講的是這個職缺你喜不喜歡,
    // 這格講的是產出來的東西好不好——兩種要分開才讀得出「哪些該回頭修 prompt」。
    var rzfb=(FB[j.id]&&FB[j.id].rzfb)||'';
    // 客製的內容怎麼來的。跟「agent 憑什麼這樣判」分開:那條講的是選哪份履歷的理由,
    // 這條講的是客製版為什麼這樣寫。使用者要看得到才給得出回饋。
    function motiveWhyHTML(j){
      var rz=j.resume||{}, tr=rz.trait||'', ev=rz.ev||'', wr=rz.why||'';
      if(!rz.custom)return '';
      if(!tr&&!ev&&!wr)return '';
      var b='';
      if(tr)b+='<div class="mw-row"><span class="mw-k">這缺在找什麼樣的人</span><span class="mw-v">'+esc(tr)+'</span></div>';
      if(ev)b+='<div class="mw-row"><span class="mw-k">對應的 JD 原句</span><span class="mw-v">'+esc(ev)+'</span></div>';
      if(wr)b+='<div class="mw-row"><span class="mw-k">為什麼這樣客製</span><span class="mw-v">'+esc(wr)+'</span></div>';
      return fold('mwhy:'+j.id,'為什麼這樣客製',b,{cls:'mwhy'});
    }
    var rz_t='<textarea class="rz-fb'+(rzfb?' has':'')+'" rows="1" placeholder="這份履歷哪裡不對?(重新準備履歷時 agent 會照著重挑)" title="重新準備履歷時 agent 會照著重挑版本和語言;內容要改用「要客製 / 上傳自己的客製版」">'+esc(rzfb)+'</textarea>';
    var save='<div class="fb-save"><span class="fb-st"></span></div>';  // 只標這張有沒有未存,存檔鈕全站只有底下那一顆
    // 管線階段(正在準備／待你決定／可投遞)要決定的是「這份履歷跟附件對不對、可不可以投」。
    // 為什麼適合你／門檻／彈藥是上游已經做完的判斷,收進「詳細」,要看再點。
    if(inApplyView){
      // 階段徽章在階段分頁裡是廢話(整頁都是同一個階段),不畫,省一列。
      // 每一階先放「這一階要他做的決定」需要的東西,其餘收進「詳細」:
      //  待你決定(直接投還是先客製):決定的依據是「為什麼適合你」,攤開在標題下面。
      //  可投遞(核准送出):代投那一塊放在履歷上面,核准鈕不用捲過履歷切換和附件清單才按得到。
      var fitTop=(ap==='ready'||ap==='prep'||(ap==='ship'&&FLOW.auto_advance))?fitLineHTML(j):'';
      var apply=formLineHTML(j,ap), vdb=verdictBlockHTML(j);
      // 「這份履歷哪裡不對」要有履歷才問得出來:準備履歷那一階還沒產出時收進詳細(寫過的照樣攤開)
      var rzTop=fitTop&&ap!=='ship'&&!(ap==='prep'&&!rzBuilt(j)&&!rzfb);
      // 用哪份履歷、哪個語言是「待你決定」那一階的事;到了可投遞、已投遞只要一行看得到寄的是哪份,要改再點開。
      if((ap==='ship'||ap==='sent')&&vdb&&shipOf(j))vdb=fold('vd:'+j.id,vdSumHTML(j),vdb,{cls:'vdfold'});
      return lockLeaving(j.id,'<article class="card compact'+(j.bk?' bk':'')+'" data-fid="'+esc(j.id)+'">'+
        // 待你決定:兩個出口(可以投了／先客製)緊接在「為什麼適合你」後面,要寄哪份履歷、附件排在下面。
        // 以前排在履歷、語言和一長串附件之後,手機上要捲 600px 才看得到要按的那顆。
        // 按鈕上面先用一行寫要寄哪份履歷、附幾份附件(#641),逐條和切換在下面。
        // 可投遞的主線是代投那一塊(apply),本來就排第一。
        headHTML(false)+factsLine(j)+claimsHTML(j)+facetsHTML(j)+fitTop+
        (ap==='ship'?apply+vdb:ap==='ready'?'<div class="stage-top">'+(shipOf(j)?'<div class="tosend"><span class="tosend-k">要寄</span>'+vdSumHTML(j)+'</div>':'')+stageRowHTML(ap,j)+'</div>'+vdb+apply:vdb+apply)+
        // 兩格筆記:「這份履歷哪裡不對」是準備區重跑時 agent 要讀的,只在正在準備、待你決定攤開;
        // 「原因」是當初表態的理由,跟改標記放在一起收進詳細。
        (function(){var sr=ap==='ready'?'':stageRowHTML(ap,j), solo=sr.indexOf('<div class="stage-row solo">')===0;
          var more=fold('cmore:'+j.id,'詳細（'+(fitTop?'':'適合理由・')+'門檻・彈藥・改標記'+(rzTop?'':'・筆記')+'）',
            '<div class="chrow">'+_tagHTML(j)+chan+'</div>'+_sumHTML(j,!!fitTop)+sentBtnsHTML(sent,j.id)+(rzTop?'':rz_t)+note_t,{cls:'cmore'});
          return '<div class="fb">'+motiveWhyHTML(j)+(solo?'':sr)+(rzTop?rz_t:'')+(solo?'<div class="fb-foot">'+more+sr+'</div>':more)+save+'</div>';})()+
        '</article>');
    }
    return lockLeaving(j.id,'<article class="card'+(j.bk?' bk':'')+'" data-fid="'+esc(j.id)+'">'+
      // 沒有標籤時通路(官方、104…)跟進板日同一行,不自己佔一行
      headHTML(true,_tagHTML(j)?'':chan)+factsLine(j)+srcLineHTML(j)+claimsHTML(j)+facetsHTML(j)+(_tagHTML(j)?'<div class="chrow">'+_tagHTML(j)+chan+'</div>':'')+_sumHTML(j)+verdictBlockHTML(j)+
      (function(){var sr=removed(j.id)?'':stageRowHTML(ap,j), solo=sr.indexOf('<div class="stage-row solo">')===0;
        // 只剩 ⋯ 的時候接在表態那一排右邊,不自己佔一排
        return '<div class="fb">'+(solo?'<div class="fb-foot mood">'+sentBtnsHTML(sent,j.id)+sr+'</div>':sentBtnsHTML(sent,j.id)+sr)+
          (removed(j.id)||ap?'':sentFoldHTML(j))+note_t+save+'</div>';})()+'</article>');
  }
  // 卡歸在哪一家:後台算好跟著職缺送來的(card.label_jobs:別名、職稱字、法律字尾、同一家只有一個寫法)
  function companyOf(j){return (j&&j.co)||'其他';}
  // 公司列上的職稱:卡名去掉跟公司名一樣的那一段(卡名有「職稱 · 公司」也有「公司 · 職稱」)。
  // 對不上(公司名是從網址取的、或有法律字尾)才用卡片自己的 title 欄;那一欄有時是舊名、截斷,甚至寫成公司,所以排第二。
  // 都沒有才照舊去掉最後一段
  function jobTitle(j){var p=cardName(j).split(' · '); if(p.length<2)return p[0];
    var co=companyOf(j).toLowerCase(), q=p.filter(function(x){return x.toLowerCase()!==co;});
    if(q.length&&q.length<p.length)return q.join(' · ');
    var t=cardName(String((j&&j.title)||'')).trim();
    return t&&t.toLowerCase()!==co?t:p.slice(0,-1).join(' · ');}
  // 公司列不用點開就看得出裡面被標成什麼:一眼知道哪家還沒看過。
  // 第三欄是滑過去看到的名字(圖示跟分頁籤同一套)
  var CODOT=[['like','thumbs-up','喜歡'],['grow','trending-up','差一點'],['meh','meh','普通'],['dislike','thumbs-down','不喜歡'],['techerr','wrench','出錯了'],
             ['prep','file-pen-line','準備履歷'],['ready','circle-check','待你決定'],['ship','rocket','可以投了'],['own','paperclip','用自己的檔'],
             ['oc_offer','party-popper','拿到 offer'],['oc_iv','messages-square','面試中'],['oc_rej','x','沒錄取'],['oc_ghost','bell-off','沒下文'],['oc_wd','undo-2','我不去了']];
  // 收起來的公司先不畫卡片,只記著待會要畫誰。「待評估」有 308 張卡分在 192 家公司底下,
  // 全部畫出來是一萬多個 DOM 節點、三萬多像素的頁面,手機光捲動就卡,而他一次只展開一家。
  var LAZY={};
  function coGroupHTML(cat,co,cc){
    var m={},seen=0;
    // 「這張用自己的檔」跟階段垂直,不能共用 f.app||f.s 那一個 key,分開數。
    cc.forEach(function(j){var f=FB[j.id]||{},k=f.app||f.s; if(k){m[k]=(m[k]||0)+1;seen++;} if(f.custom_file)m.own=(m.own||0)+1;
      if(f.app==='sent'&&f.oc)m['oc_'+f.oc]=(m['oc_'+f.oc]||0)+1;});
    // 已移除那一頁的圖示是移除前在哪一階:圖示後面直接寫短名(只有圖示要他記得 ✓ 🚀 是哪一階)
    // 「全部」那一頁一列混了好幾階,也寫字;其他頁只有手機寫(沒有滑鼠提示),桌機照舊圖示加數字
    var _rm=active==='rm', _w=_rm||active==='all';
    // 這一頁本身的階段、而且整家都在這一階(待你決定頁的「待你決定 19 · 共 19」):頁名已經說了,不再寫
    var dots=CODOT.map(function(p){return m[p[0]]&&!(p[0]===active&&m[p[0]]===cc.length)?'<span class="codot '+p[0]+'" title="'+p[2]+' '+m[p[0]]+' 張">'+ic(p[1])+
      '<span class="codot-w'+(_w?'':' m')+'">'+esc(p[2])+'</span>'+m[p[0]]+'</span>':'';}).join('');   // 跟分頁同名(待你決定、可以投了),不用短名
    var _k=coKey(cat,co);
    var _op=!!FOLD['co:'+_k];   // 一律預設關著,他自己點才開
    // 收起來的公司列也要看得出新舊:幾筆是七天內的、最新那筆多久前。
    var _fresh=cc.filter(isNew).length;
    // 已投出那一頁他在意的是投出去幾天(跟「沒下文」同一個天數),不是進板多久:改寫最近那張投出的時間
    var _sent=active==='sent';
    // 已移除那一頁寫最近那張什麼時候移除的(有記日期的才寫;單張移除沒記日期,照舊寫進板時間)
    var _rmd=_rm?cc.map(rmDay).filter(function(x){return x!==null;}):[], _how=_sent?'投出':_rmd.length?'移除':'進板';
    var _days=_rmd.length?_rmd:cc.map(function(j){return daysSince(_sent?(FB[j.id]||{}).sent_at:j.added);}).filter(function(x){return x!==null;});
    var _min=_days.length?Math.min.apply(null,_days):null;
    // 欄名(近 7 天、進板)放在 .co-k:新職缺那幾頁桌機排成表格,表頭已經寫了,格子裡就收掉
    var _age=(_min===null)?'':'<span class="coage" title="這家最新那張的'+_how+'時間">'+(_min<=0?'今天':(_min===1?'昨天':_min+' 天前'))+'<span class="co-k">'+_how+'</span></span>';
    var _newdot=_fresh?'<span class="conew'+(_fresh===cc.length&&cc.length===1&&_age&&_how==='進板'?' all':'')+'" title="'+_fresh+' 張是 '+NEW_DAYS+' 天內進板的"><span class="co-k">近 '+NEW_DAYS+' 天</span>'+_fresh+' 張</span>':'';   // 不寫「N 張新」:分頁「新職缺」的新是還沒表態,這裡是 7 天內進板,同一個字兩個意思
    var body='';
    if(_op) cc.forEach(function(j){body+=cardHTML(j);});
    LAZY[_k]=cc;
    // 公司層級的動作全部收進標題列最右的 ⋯。誤點 ⋯ 只是打開選單,代價是零;
    // 以前那三顆攤在外面(或自己佔一排),誤點「封鎖這家」整家就不見了,而且把卡片往下推一排。
    // 「其他」是認不出公司的卡,不是一家公司:沒有封鎖、找更多、併成同一家(#630)。
    // 只差大小寫、法律字尾的另一組(co_like)後台只提示,併不併他按(#632)
    var _none=co==='其他', _like=_none?'':(cc[0]||{}).co_like||'';
    var _items=(_rm?'<button class="coback" type="button" data-coback="'+escA(_k)+'">'+ic('undo-2')+' '+(_none?'這組':'這家')+'全部放回（'+cc.length+'）</button>':'')+
      (_none?'':'<button class="coseed" type="button" data-coseed="'+esc(co)+'">'+ic('search')+' 找這家更多</button>')+
      (coPrepN(cc)?'<button class="coprep" type="button" data-coprep="'+escA(_k)+'">'+ic('file-pen-line')+' '+(_none?'這組':'這家')+'全部送去準備履歷（'+coPrepN(cc)+'）</button>':'')+
      (_like?'<button class="coseed" type="button" data-comerge-from="'+escA(co)+'" data-comerge-to="'+escA(_like)+'">'+ic('link')+' 跟「'+esc(_like)+'」併成同一家</button>':'')+
      (_none?'':'<button class="coseed" type="button" data-comerge="'+esc(co)+'">'+ic('link')+' 跟別家是同一家…</button>')+
      (coRmList(cc).length?'<button class="coblock" type="button" data-corm="'+escA(_k)+'">'+ic('trash-2')+' '+(_none?'這組':'這家')+'全部移除（'+coRmList(cc).length+'）</button>':'')+
      (_none?'':'<button class="coblock" type="button" data-block="'+esc(co)+'">'+ic('ban')+' 封鎖這家</button>');
    var acts=_items?moreHTML(_items,co+' 的其他動作'):'';
    var _note=_none?'認不出是哪家公司':_like?'可能就是「'+_like+'」':'';
    // ⋯ 不能放進 <summary>:summary 本身就是一顆開合鈕,裡面再放按鈕,鍵盤與讀屏都分不清按到哪一顆(WCAG nested-interactive)。
    // 改成跟 <details> 並排、疊在公司列右端(.corow);放在 details 前面,鍵盤先到 ⋯ 再到公司列、再到展開的卡。
    // 收起來也看得到裡面是哪些職稱:照這一頁的順序列前兩個,還有更多寫「等」(張數在右邊的「共 N」)。打開時卡片自己有標題,這一行收掉
    var _tt=cc.slice(0,2).map(function(j){var w=active==='techerr'&&errWhy(j); return (w?w+':':'')+jobTitle(j);}).join('、')+(cc.length>2?' 等':'');
    // 已移除那一頁:「原本在」那一段是說明,放到公司名下面另起一行(不跟張數擠同一行),整列也不因為「都看過了」變灰(看起來像停用)
    var _dots=dots?'<span class="codots">'+(_rm?'<span class="codot-k">原本在</span>':'')+dots+'</span>':'';
    return '<div class="corow">'+acts+fold('co:'+_k,'<span class="coname-w"><span class="coname" title="'+escA(co)+'">'+esc(co)+'</span>'+
      (_note?'<span class="conote" title="'+escA(_note)+'">'+esc(_note)+'</span>':'')+
      (_rm?_dots:'')+'</span>'+(_rm?'':_dots)+'<span class="cometa">'+_newdot+_age+'</span>'+
      '<span class="con'+(cc.length===1?' one':'')+'">'+cc.length+'</span><span class="cotitles">'+esc(_tt)+'</span>',
      // 張數多的公司,打開先給一份職稱清單,點了跳到那張,不用一張一張捲著找(#626)
      (cc.length>5?fold('coidx:'+_k,'這 '+cc.length+' 張的職稱','<div class="held-sec"><ul>'+cc.map(function(j){
        return '<li><button class="todo-go" type="button" data-todogo="'+escA(j.id)+'">'+esc(jobTitle(j))+'</button></li>';}).join('')+'</ul></div>',{cls:'coidx'}):'')+
      '<div class="cards cocards" data-lk="'+esc(_k)+'">'+body+'</div>',
      {cls:'cogrp',hcls:'cohead'+(seen===cc.length&&!_rm?' done':''),hattr:' data-k="'+esc(_k)+'"'})+'</div>';
  }
  // 公司第一次展開才畫卡片(收著的 LAZY 先記著要畫誰)。點下去那一刻就畫,不等 toggle,
  // 點完馬上看得到卡;程式直接把它打開(toggle)也會走到這裡。
  function fillCo(d){var box=d.querySelector('.cocards'), k=(d.getAttribute('data-fold')||'').slice(3);
    if(!box||box.firstChild||!LAZY[k])return;
    box.innerHTML=LAZY[k].map(function(j){return cardHTML(j);}).join('');
    LAZY[k].forEach(function(j){refreshCard(j.id);}); autogrowAll(box);
  }
  // 公司清單:整頁一個順序,同一家合成一列。找工作頁和管線那幾頁都走這一支。
  // 排序是整頁的事,類別是上面的篩選,版面不替他分段(以前先切類別再各自排,選了「剛進板」
  // 還要滑完某一類的幾十筆才看得到別的類別最新的)。
  // 管線頁也不按類別分段:用哪份履歷看履歷與語言,跟類別無關。
  // 順序只在條件變了才重算:標記會改變排序值(把一家最新的那缺移走,它就從「今天」掉到
  // 「19 天前」),不鎖的話他按一下,正在看的那家就從第 10 列飛到第 108 列。
  var ORD2={};
  // 已投出一頁分四區,同一家公司可能同時在兩區(一張等回音、一張沒錄取):各區的公司列要用各自的 key,
  // 不然展開時畫的是後畫那一區的卡(LAZY 被蓋掉)、開合也連動。其他頁一頁只有一組,照舊用公司名。
  function coCat(sec){return /^sent-/.test(sec||'')?sec:'';}
  function _grouped(list,sec){
    // 新職缺那幾頁(browse)桌機排成表格:公司｜職缺｜近 7 天｜進板｜共,表頭一列
    var g=_coOrder(list,sec), out='<div class="cogrid'+(sec==='browse'?' cotable':'')+'">'+
      (sec==='browse'?'<div class="cothd" aria-hidden="true"><span>公司</span><span>職缺</span><span>近 '+NEW_DAYS+' 天</span><span>進板</span><span>共</span></div>':'');
    g.cos.forEach(function(co){out+=coGroupHTML(coCat(sec),co,sortJobs(g.byCo[co]));});
    return out+'</div>';}
  // 公司的順序(畫公司列、「一張一張看」排卡片共用,兩邊看到的順序一樣)
  function _coOrder(list,sec){
    sec=sec||active;
    var sig=[active,activeCat,activeFacet,searchQuery,JSON.stringify([FV,FU]),sortBy].join('\u0001');
    var byCo={},coOrder=[];
    list.forEach(function(j){var co=companyOf(j);if(!byCo[co]){byCo[co]=[];coOrder.push(co);}byCo[co].push(j);});
    coOrder.sort(function(a,b){
      if((a==='其他')!==(b==='其他'))return a==='其他'?1:-1;
      if(sortBy==='co')return a.localeCompare(b);
      // 排序看「這家最新那筆多久前」,最新的公司排前面
      // 已移除那一頁看的是什麼時候移除的(整批移除記了日期;單張移除沒記日期,排在有日期的後面)
      function newest(co){return Math.min.apply(null,byCo[co].map(function(j){
        if(sec==='rm'&&sortBy!=='posted'&&sortBy!=='few'){var r=rmDay(j); return r==null?9e8:r;}
        var d=daysSince(sortBy==='posted'||sortBy==='few'?j.posted_at:j.added); return d==null?9e9:d;}));}
      function oldest(co){return Math.max.apply(null,byCo[co].map(function(j){
        var d=daysSince(j.posted_at); return d==null?-1:d;}));}
      if(sortBy==='oldest')return oldest(b)-oldest(a)||a.localeCompare(b);
      if(sortBy==='few'){var ca=Math.min.apply(null,byCo[a].map(crowdOrd)), cb=Math.min.apply(null,byCo[b].map(crowdOrd));
        if(ca!==cb)return ca-cb;}
      if(sortBy==='fit'||sortBy==='odds'){var _by=sortBy==='fit'?fitOf:oddsOf, fa=Math.max.apply(null,byCo[a].map(_by)), fb2=Math.max.apply(null,byCo[b].map(_by));
        if(fa!==fb2)return fb2-fa;}
      return newest(a)-newest(b)||byCo[b].length-byCo[a].length||a.localeCompare(b);});
    var fz=ORD2[sec];
    if(fz&&fz.sig===sig){var _p={};fz.cos.forEach(function(c,i){_p[c]=i;});   // 新出現的排在後面
      coOrder.sort(function(a,b){var ia=_p.hasOwnProperty(a)?_p[a]:9e9,ib=_p.hasOwnProperty(b)?_p[b]:9e9;return ia-ib;});}
    ORD2[sec]={sig:sig,cos:coOrder.slice()};
    return {cos:coOrder,byCo:byCo};}
  // 「現在卡在哪」:board_status.py --write 把機械檢查的結果寫進 data.status,
  // 這裡只負責顯示。他打開看板就知道欠什麼,不用來問人。
  function statusHTML(kind){
    var st=D.status; if(!st)return '';
    // 驗收報告是上次重建時寫的:之後移除、搬到別階的卡不算(不然這一頁掛著看不到那張卡的警告)
    var here=function(x){return x.stage===kind&&placeOf(x.jid)===kind;};
    // 可以投了:已經列在「這一頁要你處理的」那幾張(附了解法)不在這裡再講一次,這裡只算框裡沒列到的
    var listed=function(id){if(kind!=='ship')return false; var j=jobOf(id); if(!j)return false; var S=cardState(j); return !S.locked&&!S.busy&&!!S.todo;};
    var mine=(st.issues||[]).filter(function(x){return here(x)&&issueHolds(x)&&!listed(x.jid);});
    var soft=(st.issues||[]).filter(function(x){return here(x)&&!issueHolds(x);});
    var what='履歷頁數、附件檔案與頁數';
    var note=soft.length?'<div class="stbar ok">'+soft.length+' 張還沒確認職缺還在不在(不擋)</div>':'';
    // 全過關是「沒事」,佔一整塊等於把好消息當成通知在推。縮成一行小字,細節 title 裡有。
    // 驗收報告沒列問題,不代表這一階的卡都能往下走(例如驗收還沒跑完):照卡上實際擋住的張數講,
    // 不然上面寫「2 張沒過驗收」、下面寫「都過關」,兩句打架
    var held=(kind==='ready'||kind==='ship')?onPage(kind).filter(function(j){return shipBlocked(j)&&!listed(j.id);}).length:0;
    if(!mine.length&&held)return '<div class="stbar bad"><span class="sthd">'+held+' 張還不能往下走</span>,原因寫在各張卡上</div>'+note;
    // 準備履歷:驗收只查履歷頁數、附件這些,還沒產履歷的卡不算「過關」。先講還有幾張沒開始、要按哪一顆
    var wait=kind==='prep'?onPage('prep').filter(function(j){return !rzBuilt(j);}).length:0;
    // 準備履歷那一頁一份履歷都還沒產出時,沒有東西可以驗收:不寫「沒查到問題」(他會以為這一階沒事了)
    var built=kind==='prep'?onPage('prep').length-wait:-1;
    var okLine=!built?'':'<div class="stbar ok" title="'+esc(st.at)+' 查過 '+what+'">'+(built>0&&wait?'已產出的 '+built+' 張':'')+'驗收沒查到問題(查的是'+what+')</div>';
    if(!mine.length)return okLine+note;
    // 同一個原因卡住 22 張就印 22 行一模一樣的字,等於把唯一的訊息埋在重複裡。
    // 同因歸成一行,只在張數少的時候才列出是哪幾張。
    var by={},order=[];
    mine.forEach(function(x){if(!by[x.msg]){by[x.msg]=[];order.push(x.msg);}by[x.msg].push(x.t);});
    var li=order.map(function(m){var ts=by[m];
      if(ts.length===1)return '<li>'+esc(ts[0])+'<em>'+esc(m)+'</em></li>';
      return '<li><b>'+ts.length+' 張</b><em>'+esc(m)+'</em>'+
        (ts.length<=6?'<span class="stwho">'+ts.map(esc).join('、')+'</span>':'')+'</li>';}).join('');
    // 收成一行:每張卡上本來就寫了自己的原因,這裡是總表。攤開的話手機上一整塊擋在卡片前面。
    // 「·」用不斷行空白黏在前一段後面:折行時新的一行不會以「·」開頭
    // 標題一句講結論(擋住的是哪種);不擋的(還沒查職缺在不在)放進打開後的內容,「驗收」查什麼也寫在打開的第一行
    var sum=mine.length+' 張沒過驗收';
    return fold('st:'+kind,'<span class="sthd">'+sum+'</span>',
      '<div class="stwhen">驗收是送出前的機械檢查,查'+what+'('+esc(st.at)+')</div><ul>'+li+'</ul>'+
      (soft.length?'<div class="stwhen">另外 '+soft.length+' 張還沒查職缺在不在,照常可以投</div>':''),{cls:'stbar bad stfold'});
  }
  // 「正在準備」「待你決定」各自獨立分頁,點哪個只看哪塊。
  // ---- 🌱 指名要找的:他在卡片/公司列上點「找類似的」「找這家更多」,先累積成一張清單 ----
  // 不是第四種找法:就是「更深」,範圍由他指定(find 那邊統一處理)。
  // 為什麼累積不是點了就跑:找缺那隻 agent 的固定成本是十幾分鐘,而且一次只開一隻;
  // 分開點本來就會排隊,與其隱形排隊,不如給他一張看得見、可以刪的清單,按一次一起跑。
  // 找缺那隻 agent 要不要放手自己派幾隻。預設關著(他原本的規則:一輪一隻,平行吃不到 cache
  // 又拖垮電腦);他實測「少約束品質反而好」,所以給他自己撥,不由我改他的規則。
  function agentFree(){return !!FB['__agentfree__'];}
  function agentFreeHTML(){
    var on=agentFree();
    return '<div class="pb-more afree"><button class="afree-b'+(on?' on':'')+'" type="button" data-afree="1"'+
      ' title="開:prompt 會加一句「要派幾隻 agent、怎麼找、怎麼判斷都你自己決定」。關:照原本的規矩,一輪只派一隻">'+
      '要派幾隻 agent <b>'+(on?'它自己決定':'只派一隻')+'</b>'+'</button></div>';
  }
  function toggleAgentFree(){
    var on=!agentFree();
    // 關掉要寫 0,不能 delete:存檔只送「還存在的 key」,delete 掉的那一筆永遠送不出去,
    // 伺服器上會一直停在舊值(看起來就是按了開關沒反應)。
    FB['__agentfree__']=on?1:0; renderFind();
    edit(['__agentfree__'],on?'找缺時讓 agent 自己決定要派幾隻':'找缺時只派一隻 agent');
  }
  function seedList(){return Array.isArray(FB['__seeds__'])?FB['__seeds__']:[];}
  function hasSeed(k,v){return seedList().some(function(x){return x.k===k&&x.v===v;});}
  function seedAdd(k,v,label){
    if(hasSeed(k,v)){snack('這個已經在清單裡了'); return;}
    var l=seedList().slice(); l.push({k:k,v:v,t:label||v});
    FB['__seeds__']=l; renderFind();
    edit(['__seeds__'],'加進「指名要找的」('+l.length+' 個),到最上面「找新職缺」按一次一起跑');
  }
  function seedDel(k,v,quiet){
    FB['__seeds__']=seedList().filter(function(x){return !(x.k===k&&x.v===v);});
    dirty['__seeds__']=true; renderFind(); renderAll(); refreshBar(); scheduleSave(900);
    if(!quiet)snack('拿掉了');
  }
  function seedRowsHTML(){
    var l=seedList(); if(!l.length)return '';
    return '<div class="seedbox"><div class="seedhd">'+ic('sprout')+' 指名要找的 <span class="n">'+l.length+'</span></div>'+
      '<div class="seedlist">'+l.map(function(x){
        return '<div class="seedrow"><span class="seedk">'+(x.k==='co'?'這家更多':'類似這張')+'</span>'+
          '<span class="seedt">'+esc(x.t||x.v)+'</span>'+
          '<button class="seeddel" type="button" data-seeddel="'+escA(x.k+'|'+x.v)+'" aria-label="拿掉">'+ic('x')+'</button></div>';
      }).join('')+'</div>'+
      '<button class="stage-b adv" type="button" data-find="seed"'+(FIND.running?' disabled':'')+
        '>'+ic('play')+' 照這 '+l.length+' 個找</button></div>';
  }
  // 封鎖區裡的一家:點開看得到這家每一張缺,兩顆按鈕分開——解除封鎖、真的清掉。
  // 清掉走既有的「🗑 已移除」(那裡一樣放得回來),不另外做一種刪除。
  function blockedGroupHTML(co){
    var cc=coJobs(co).filter(function(j){return !removed(j.id);});
    var body='<div class="cards">'+(cc.length?cc.map(function(j){return cardHTML(j);}).join('')
              :'<p class="applyempty">這家目前沒有還在板上的缺。</p>')+'</div>';
    // 兩顆按鈕放在展開後的內容最上面,不擠在那一行(那一行是開合用的,裡面不能再有按鈕)
    var acts='<div class="blk-acts"><button class="stage-b" type="button" data-unblock="'+esc(co)+'">↩︎ 解除封鎖</button>'+
      (cc.length?('<button class="stage-b rm" type="button" data-blockdel="'+esc(co)+'">'+ic('trash-2')+' 真的清掉這 '+cc.length+' 張</button>'):'')+'</div>';
    return fold('blk:'+coKey('',co),
      '<span class="coname">'+esc(co)+'</span><span class="con">'+cc.length+'</span>',
      acts+body,{cls:'cogrp blkgrp',hcls:'cohead'});
  }
  function blockDelete(co){
    var cc=coJobs(co).filter(function(j){return !removed(j.id);});
    if(!cc.length){snack('「'+co+'」沒有可以清的缺'); return Promise.resolve([]);}
    return pressAll(cc.map(function(j){return [j.id,null,{rm:today()}];}),function(n){return '已把「'+co+'」的 '+n+' 張收進「已移除」';});
  }
  function blockListDone(button,accepted,problem){button.disabled=false;var ov=$('rzmodal');
    if(!ov||!ov.classList.contains('block-list'))return;
    if(accepted){closeModal();return;}
    var status=ov.querySelector('[data-block-status]');if(status){status.hidden=false;status.textContent=problem;}}
  // 「🚫 已封鎖 N 家」:封鎖名單(每家點開看得到是哪幾張,可以解除或真的清掉)
  function openBlockList(){
    var bl=FB['__block__']||[];
    if(!bl.length){closeModal(); return;}
    modal('<div class="rzm-box"><button class="rzm-x" type="button">'+ic('x')+' 關閉</button>'+
      '<h2 class="applyhd">已封鎖的公司 <span class="n">'+bl.length+'</span></h2>'+
      '<p class="applyempty">這幾家的缺不顯示在任何分頁,找缺也不會再挖。解除封鎖就回到原本的分頁。</p>'+
      '<p class="applyempty" data-block-status hidden></p><div class="cogrid">'+bl.map(blockedGroupHTML).join('')+'</div></div>','block-list');
  }
  // 封鎖名單蓋在畫面上(不在 #app 裡):解除、清掉在這裡接,做完名單跟著更新
  document.addEventListener('click',function(e){
    if(!(e.target.closest&&e.target.closest('#rzmodal')))return;
    var ub=e.target.closest('[data-unblock]'), bd=e.target.closest('[data-blockdel]');
    if(ub){e.preventDefault(); toggleBlock(ub.getAttribute('data-unblock')); openBlockList(); return;}
    if(bd){e.preventDefault(); if(bd.disabled)return; bd.disabled=true;
      var ov=$('rzmodal'), status=ov&&ov.querySelector('[data-block-status]');if(status)status.hidden=true;
      var company=bd.getAttribute('data-blockdel'), expected=coJobs(company).filter(function(j){return !removed(j.id);}).length;
      blockDelete(company).then(function(ok){blockListDone(bd,ok.length===expected&&expected>0,'後台未接受清除，職缺仍保留。請稍後再試。');},
        function(err){blockListDone(bd,false,err.message||'清除失敗，職缺仍保留。請稍後再試。');});
      return;}
  });
  // 一次移除的(可能已關、放太久的普通、封鎖後清掉)記的是移除那天:同一天移除的一顆鈕整批放回,不用一張一張按,也不用趕在訊息條消失前按復原。
  // 單張移除記的是 1,不算在裡面
  function rmDay(j){var v=(FB[j.id]||{}).rm; return typeof v==='string'&&/^\d{4}-\d\d-\d\d$/.test(v)?daysSince(v):null;}
  function rmBatches(arr){var by={};
    arr.forEach(function(j){var v=(FB[j.id]||{}).rm; if(typeof v==='string'&&/^\d{4}-\d\d-\d\d$/.test(v))(by[v]=by[v]||[]).push(j.id);});
    return by;}
  // 每個移除日期都有一顆;最近三天攤開,更早的收在同一個開合裡(全攤會把卡推到第二屏後面)
  function rmBackHTML(arr){var by=rmBatches(arr), days=Object.keys(by).sort().reverse();
    var bt=function(d){return '<button class="stage-b" type="button" data-rmback="'+escA(d)+'">'+ic('undo-2')+' 放回 '+esc(mdOf(d))+' 移除的 '+by[d].length+' 張</button>';};
    var more=days.length>4?fold('rmback:more','更早 '+(days.length-3)+' 天移除的','<div class="rmback">'+days.slice(3).map(bt).join('')+'</div>',{cls:'rmback-more'}):'';
    return days.length?'<div class="rmback">'+(more?days.slice(0,3):days).map(bt).join('')+more+'</div>':'';}
  function rmBack(d){var ids=rmBatches(onPage('rm'))[d]||[];
    pressAll(ids.map(function(id){return [id,null,{rm:null}];}),function(n){return '已把 '+mdOf(d)+' 移除的 '+n+' 張放回看板(回到原本的分頁)';});}
  function renderRemoved(){
    inApplyView=false;
    var arr=onPage('rm');
    // 封鎖不是刪掉:那幾家的缺還在,只是收在這裡。以前這裡只列公司名,缺本身一張都看不到,
    // 誤按就等於整家憑空消失、也沒得檢查按錯沒有。現在一家一組、點開看得到每一張,
    // 要真的清掉是另一顆按鈕(而且是收進「已移除」,那裡也放得回來)。
    // 封鎖的公司不放這裡:封鎖是「公司」,已移除是「卡片」;封鎖名單在篩選列「🚫 已封鎖 N 家」點開看
    var hits=qHits(arr), q=searchQuery&&arr.length;
    var h='<div class="applygrp"><h2 class="applyhd">已移除 '+(q?qHead(hits,arr):'<span class="n">'+arr.length+'</span>')+'</h2>'+
      (q?(hits.length?_grouped(hits,'rm'):qNone('已移除')):'')+
      '<p class="applyempty">'+(rmBackHTML(arr)?'按日期整批放回;整家按公司列右邊的 ⋯「這家全部放回」;單張打開那家,在卡上按「↩︎ 放回看板」。':'整家按公司列右邊的 ⋯「這家全部放回」;單張打開那家,在卡上按「↩︎ 放回看板」。都回到原本的分頁。')+'</p>'+rmBackHTML(arr)+
      (q?'':arr.length?_grouped(arr,'rm'):'<p class="applyempty">沒有移除任何職缺</p>')+'</div>';
    $('app').innerHTML=h; refreshAllCards(); autogrowAll($('app'));
  }
  // 已投遞一頁分四區:Offer、面試中、等回音、已結束。卡在哪一區在他進這一頁時定下來,
  // 在這一頁上改結果只換卡上的字,不會把卡搬到別區(他手指還停在原處);切走再回來才重排。
  var SECSNAP={};
  // 已投出頁的狀態篩選(全部/等回音/面試中/Offer/已結束):只篩畫面,不改卡的狀態
  var sentSec='all';
  function secOf(f){var s=f.oc||''; return OC_END[s]?'end':(s||'wait');}
  function todoRmList(){return onPage('ship').filter(function(j){var S=cardState(j);
    return !S.locked&&!S.busy&&S.todo&&(S.fix||[]).some(function(b){return b.b==='rm';});});}
  // 這一頁要你處理的:一條一行,點名字跳到那張卡(打開那家、捲過去、閃一下)。沒事就不畫。
  function todoHTML(kind,arr){
    var rows=[];
    arr.forEach(function(j){var m=FB[j.id]||{}, a=m.apply||{}, f=m.form, why='', btn='', how='';
      if(kind==='ship'){
        // 要不要列、列什麼,跟卡上同一個判斷(cardState);只有頁面還在、叫得回那段對話才給 👀
        var S=cardState(j); if(S.locked||S.busy)return;
        why=S.todo;
        // 卡上那幾顆解法(不投了就移除、處理好了讓 agent 重填)也放在這一列,不用先跳到卡上找。
        // 要先看頁面的(確認送出)、要打字的(要 agent 改)留在卡上:點名字跳過去
        // 這裡的解法一律是次要按鈕:這一塊只有一顆實心(有答案待確認時是「一條一條確認答案」)
        // 要他本人登入、驗證的(接手):頁還開著就給同一顆 👀(data-livego,後台把 ego lite 裡那一頁叫到跑看板的那台電腦前面),
        // 不用他自己去找分頁;頁已經不在了就叫不出來,照實講,唯一的解法是讓 agent 重開那一頁(上面那顆),它停在登入那一步時 👀 就會出現
        // 手機上接手的那幾顆按鈕本身就寫「要到跑看板的那台電腦上處理」(.on-mac 只在手機出現):那一頁只會跳到那台電腦前面
        var hb=(a.block||{}).kind==='human', mac=hb?'<span class="on-mac"> · 要到跑看板的那台電腦上處理</span>':'';
        if(why)btn=S.fix.map(function(b){return apBtnHTML(Object.assign({},b,{adv:false}),escA(j.id)).replace('class="stage-b','class="stage-b todo-b')
          .replace(/<\/button>$/,b.b==='rm'?'</button>':mac+'</button>');}).join('');
        if(why&&S.eye)btn+='<button class="ap-undo" type="button" data-livego="'+escA(j.id)+'"'+(hb?' title="把 '+AGENT+' 的瀏覽器(跑看板那台電腦上的 ego lite)裡的這一頁叫到前面"':'')+'>'+ic('eye')+' 看頁面'+mac+'</button>';
        // 怎麼做寫成編號步驟(以前一句話三層括號,看不出第一步是什麼)。登入一定在跑看板的那台電腦上:agent 的瀏覽器開在那裡,手機叫不出那一頁
        if(why&&hb){var where='在跑看板的那台電腦上';
          how='<ol class="todo-steps">'+(S.eye?['按「看頁面」:那一頁會跳到'+where+'的螢幕最前面',where+',在那一頁登入','登入好了,按卡上的「要 '+AGENT+' 改」,'+AGENT+' 在同一頁接著填']
            :['按「讓 '+AGENT+' 重開那一頁」(原本那一頁已經不在了,叫不出來)','等它停在登入那一步,這裡會出現「看頁面」','按「看頁面」,'+where+'在跳出來的那一頁登入','登入好了,按卡上的「要 '+AGENT+' 改」,'+AGENT+' 接著填'])
            .map(function(x){return '<li>'+esc(x)+'</li>';}).join('')+'</ol>';
          // 登入不從看板代傳:密碼不該經過看板,會操作已登入瀏覽器的入口也不該開在沒有登入機制的看板上。手機用系統的遠端桌面看同一個畫面
          how+='<p class="cfg-help">人不在那台電腦前:手機用遠端桌面 App 連過去(那台 Mac 要先在「系統設定 → 一般 → 共享」打開「螢幕共享」),一樣照上面做。</p>';
          // 步驟收在一行開合裡:攤開四步會把這一頁的卡推到第二屏後面
          how=fold('todohow:'+j.id,'要在跑看板的那台電腦上處理,手機可以遠端連過去 · '+(S.eye?3:4)+' 步',how,{cls:'todo-how'});}
      }
      // 已投遞只列對方要他本人動手的事。看懂回音、改狀態是 agent 的事,不丟「看一下」給他。
      if(kind==='sent'){var td=rpTodos(m); if(td.length){why='要你做:'+td.map(function(x){return x.todo;}).join(';');
        btn='<button class="ap-undo" type="button" data-rpdone="'+escA(j.id)+'">做好了</button>';}}
      // 左邊是哪張、為什麼(各一行),解法按鈕一律靠右排成一欄:以前按鈕接在理由句尾,每一列停在不同位置,眼睛得一列一列找
      if(why)rows.push('<li><div class="todo-main"><button class="todo-go" type="button" data-todogo="'+escA(j.id)+'">'+esc(cardName(j))+'</button>'+
        '<span class="todo-why">'+esc(why)+'</span>'+how+'</div>'+(btn?'<span class="todo-acts">'+btn+'</span>':'')+'</li>');});
    // 一次最多攤開三件:十件全攤,手機上一整屏都是它,卡片被推到第二屏後面。其餘收在同一個開合裡。
    var more=rows.length>4?fold('todo:'+kind,'還有 '+(rows.length-3)+' 件','<ul>'+rows.slice(3).join('')+'</ul>',{cls:'todo-more'}):'';
    var na=kind==='ship'?ansTodo().length:0;
    if(!rows.length&&!na)return '';
    // 待確認的答案也擋著投遞:算進同一個標題,不然處理完列出來的幾件,他會以為沒事了
    // 一次一條打開來看、改或確認(不是一鍵全部核准);幾條已經寫在左邊標題,鈕上不再數一次
    // 答案沒確認是這一頁最大的卡點:這顆是待處理那一塊裡唯一的實心按鈕
    var aq=na?'<button class="stage-b adv ansq-go" type="button" data-ansq="1" title="一次打開一條:看題目、看 '+escA(AGENT)+' 推論的,改或確認,也可以先跳過">一條一條確認答案</button>':'';
    var head=[rows.length?rows.length+' 件':'',na?na+' 條常用答案待你確認':''].filter(Boolean).join(' + ');
    // 好幾張都是職缺關了、解法是「不投了,移除」:一顆鈕一起移除(一樣可以復原、在「已移除」整批放回)
    // 按之前看得到是哪幾張、可以取消勾(批次預覽,跟可能已關、送去可以投了同一套):按鈕上的張數是勾著的
    var trl=kind==='ship'?todoRmList():[];
    var rmAll=trl.length>1?'<button class="stage-b todo-b" type="button" data-todorm="1"'+(bulkN('todorm',trl)?'':' disabled')+'>移除職缺關了或換了的 <b class="bulk-n" data-bulkn="todorm">'+bulkN('todorm',trl)+'</b> 張</button>'+
      bulkPvHTML('todorm',trl,'職缺關了或換了、不投了的。沒勾的這次不移除。移除的在「已移除」,那一頁可以整批放回。',function(j){return esc(cardState(j).todo||'');}):'';
    return '<div class="todo"><div class="todo-top"><b class="todo-h">要你處理:'+head+'</b>'+aq+rmAll+'</div>'+
      (rows.length?'<ul>'+(more?rows.slice(0,3):rows).join('')+'</ul>':'')+more+'</div>';
  }
  // 📬 查應徵進度(tools/progress.py):agent 查設定的信箱和適用的應徵紀錄頁,程式讀分頁、核對引用後改狀態,送出太久沒回音記沒下文。
  var REPLIES={};
  // 每條「跑」的那一列:自動流程開著就標出來;開啟之前就在這一階的舊卡要不要也交給它,一顆按鈕
  // 開啟自動流程那一刻就在這一階的舊卡裡,按「開自動前就在的 N 張也交給自動」會交出去的那幾張。按鈕的張數跟按下去交的是同一份:
  // 以前按鈕只算沒填過的,按下去卻把這一階全部交出去(頁面不見了的舊卡也被自動重填)
  function autoOld(stage){
    if(stage==='prep')return prepWhyIds('old');   // 準備履歷的原因後台給(next_step.prep_why):試過一次的交出去也不會接,不算
    var skip=(FB['__auto__']||{}).skip||[];
    return onPage(stage).filter(function(j){var f=FB[j.id]; return skip.indexOf(j.id)>=0&&
      !(stage==='ship'&&((f.form||{}).lock||f.apply))&&!(stage==='prep'&&j.prep_note);}).map(function(j){return j.id;});}
  function autoBarHTML(stage){
    var key={prep:'auto_prep',ship:'auto_fill',sent:'replies_at'}[stage]; if(!FLOW[key])return '';
    var A=FB['__auto__']||{}, old=autoOld(stage).length;
    var what={prep:'有新卡就自動準備',ship:'進來就讓 '+AGENT+' 填表,停在送出前',sent:'每天 '+esc(FLOW.replies_at)+' 自動查'}[stage];
    // 自動那一格跟「開自動前就在的 N 張也交給自動」包成一組:那顆講的是自動的範圍,跟旁邊「讓 Agent 填表單」不是同一層的動作,
    // 以前長得跟主按鈕一樣大、自己佔一行,看起來像第二個要按的事
    // 自動停著的狀態放在這一組後面:放在中間,它的 flex:1 會把文字鈕推到列的右端
    return '<span class="auto-grp"><span class="auto-chip" title="設定 → 自動流程可以關">'+ic('bot')+' 自動:'+what+'</span>'+
      (stage!=='sent'&&old?'<button class="auto-take" type="button" data-autotake="'+stage+'">開自動前就在的 '+old+' 張也交給自動</button>':'')+'</span>'+
      (A.blocked&&stage!=='prep'?(/ego|瀏覽器/.test(A.blocked)
        ?'<button class="stage-b" type="button" data-gocfg="cfg:agent" title="設定 → Agent 與瀏覽器:檢查 ego">'+ic('triangle-alert')+' 自動停著:'+esc(A.blocked)+' '+ic('arrow-right')+' 去檢查</button>'
        :'<span class="prep-st bad">'+ic('triangle-alert')+' 自動停著:'+esc(A.blocked)+'</span>'):'');
  }
  // 排程的查應徵進度今天沒跑成:自動流程(autopilot.plan)隔一段時間再試,當天最多再試幾次:數字是後台設定送來的(cfg.reply_retry)。
  // 照 __auto__ 記的「今天再試過幾次」照實講會不會再試、幾點;不是排程的那天(他自己按的、排程沒開)不講
  var REPLY_RETRY=CFG.reply_retry||{max:0,gap:0};
  function replyRetryHTML(p){
    if(p.url)p=p.round||{};   // 上一輪是「只查這張」:要不要再試看每天那一輪的(#391)
    var A=FB['__auto__']||{}, t=p.finished_at||p.t0, d=today();
    if(!FLOW.replies_at||!t||A.replies_day!==d||['failed','died'].indexOf(p.phase)<0)return '';
    function dayOf(x){return x.getFullYear()+'-'+('0'+(x.getMonth()+1)).slice(-2)+'-'+('0'+x.getDate()).slice(-2);}
    if(dayOf(new Date(t*1000))!==d)return '';
    var r=A.replies_retry||{}, n=r.day===d?(+r.n||0):0, next=new Date((t+REPLY_RETRY.gap)*1000);
    if(n<REPLY_RETRY.max&&dayOf(next)===d)
      return '<span class="prep-st rp-retry">'+ic('repeat')+' '+('0'+next.getHours()).slice(-2)+':'+('0'+next.getMinutes()).slice(-2)+
        ' 之後自動再試(今天第 '+(n+1)+'/'+REPLY_RETRY.max+' 次)</span>';
    return '<span class="prep-st rp-retry">'+(n>=REPLY_RETRY.max?'今天自動再試 '+n+' 次都沒成,不再試了':'今天來不及再試了')+
      ';明天 '+esc(FLOW.replies_at)+' 照排程再查,要現在查就按「查應徵進度」</span>';
  }
  function repliesBarHTML(){
    var all=onPage('sent'), p=REPLIES||{}, n=all.filter(function(j){return ['rej','wd'].indexOf(FB[j.id].oc||'')<0;}).length, st='';
    // 已投出的張數跟要查的張數不一樣時講差在哪:沒錄取、我不去了的已經結案,不再查
    var skip=all.length-n, skipN=skip&&!p.running?'<span class="prep-st">已結案的 '+skip+' 張(沒錄取、我不去了)不查</span>':'';
    if(p.running)st='<span class="prep-st run">'+ic('hourglass')+' '+AGENT+' 正在查應徵進度'+(p.n?'('+p.n+' 張)':'')+'　· 已 '+minsOf(p)+' 分鐘</span>';
    else if(p.phase==='done')st='<span class="prep-st ok">上一輪 '+hhmm(p.finished_at)+' 查完:'+esc(p.msg||'沒有新回音')+'</span>';
    // 部分完成(有來源進不去、有卡這輪沒查完)、沒跑成都要講,附「看紀錄」;📣 回報叫他按的就是這一顆
    else if(p.phase==='incomplete')st='<span class="prep-st bad">'+ic('triangle-alert')+' 上一輪 '+hhmm(p.finished_at)+' 部分完成:'+esc(p.msg||'有卡這一輪沒查完')+'</span>'+'<button class="cfg-b" type="button" data-showlog="replies">看紀錄</button>';
    else st=phaseSt(p,'replies');
    if(p.url&&!p.running&&['failed','died'].indexOf(p.phase)<0)st+=replyRetryHTML(p);
    return '<div id="replybar" class="prepbar'+(p.running?' run':'')+'">'+
      (p.running?'':runNHTML('replies',n))+
      '<button class="stage-b adv" data-replyrun="1" type="button"'+((p.running||!n)?' disabled':'')+
      ' title="查你設定的信箱和適用的應徵紀錄頁,照回音改狀態(可以復原);送出後太久沒回音的記成沒下文">'+
      (p.running?AGENT+' 查應徵進度中…':ic('mail')+' 查應徵進度('+runNOf('replies',n)+' 張)')+'</button>'+skipN+st+(p.rounds&&!p.running?roundLink('',p.rounds):'')+autoBarHTML('sent')+runCtlHTML('replies',p)+pvBtn('replies')+'</div>';
  }
  function refreshRepliesUI(){var b=$('replybar'); if(b){var x=document.createElement('div'); x.innerHTML=repliesBarHTML(); b.replaceWith(x.firstElementChild);}}
  // 卡上的回音:agent 自動改了狀態就講依據、可以復原;回音一則一行,點開看原文連結。
  // 跟 tools/progress.py KIND_WORD 同一張表(GLOSSARY 回音四種);表外的是 agent 原字,照原字顯示
  var RP_KIND={confirm:'確認信',reject:'拒絕',interview:'面試或測驗邀請',offer:'錄取'};
  // 結案了(沒錄取、沒下文、我不去了)對方要的事也不用做了,不再掛「要你做」;按復原回到等回音、面試,待辦跟著回來
  function rpMaybe(f){return ((f.replies||{}).items||[]).filter(function(x){return x.maybe&&x.maybe.length&&!x.maybe_ok;});}
  function rpTodos(f){if(OC_END[f.oc])return []; return ((f.replies||{}).items||[]).filter(function(x){return x.todo&&!x.done;});}
  function replyLineHTML(id,f){
    var r=f.replies||{}, items=(r.items||[]).slice().sort(function(a,b){return String(b.date).localeCompare(String(a.date));}), h='';
    var checkedAt=r.at;
    var nu=(r.unchecked_sources||[]).length, ns=(r.unshot_sources||[]).length;
    if(checkedAt)h+='<div class="fm-line rp-checked">'+ic('calendar')+' '+esc(mdOf(checkedAt))+' 查過'+
      (items.length?'':'，沒有回音')+(nu||ns?'':' '+roundLink(id,r.rounds))+'</div>';
    function sourceLine(x,kind){
      var name=esc(x.source||'未標記來源'), url=safeUrl(x.url||'');
      if(url)name='<a href="'+escA(url)+'" target="_blank" rel="noopener">'+name+'</a>';
      var detail=kind==='unshot'?'讀到了，沒有截圖':'這一輪沒查過';
      return '<div class="fm-line"><span class="ap-bad">⚠ '+(name?name+' '+detail:detail)+'</span>'+
        (x.reason?'<div>agent 說：'+esc(x.reason)+'</div>':'')+'</div>';
    }
    // 程式自己讀不到的照實講;只有 agent 這樣說的標明是 agent 的說法(#591 US16)。
    // 第一層只寫幾個來源沒查、幾個沒截圖,每個來源一行收進「看證據」(#807 第 1 點)
    if(nu||ns)h+=fold('rpsrc:'+id+':'+(r.at||''),[nu?srcTag('程式沒比到')+' '+nu+' 個來源沒查':'',ns?srcTag('程式讀到')+' '+ns+' 個沒截圖':'']
      .filter(Boolean).join(' ')+' <span class="ev-open">看證據</span>',
      (r.unchecked_sources||[]).map(function(x){return sourceLine(x,'unchecked');}).join('')+
      (r.unshot_sources||[]).map(function(x){return sourceLine(x,'unshot');}).join('')+roundLink(id,r.rounds),{cls:'ev-fold'});
    var oa=f.oc_auto, by=oa&&(r.items||[]).filter(function(x){return x.id===oa.by;})[0];
    // 信算哪一種是 agent 判斷(程式核對不了):標明、附它抄的那一句原文(程式核對過在信裡);
    // 程式沒讀到原文的(agent 補查的來源)照實講。程式自己記的沒下文不是 agent 判斷
    if(oa)h+='<div class="fm-line rp-auto">'+ic('bot')+' '+esc(mdOf(oa.at))+(oa.s==='ghost'?' 照':' agent 判斷,照')+
      // 有它抄的那一句就用那一句;舊的回音沒有,用標題、摘要開頭,再沒有就用種類
      (oa.s==='ghost'?'「'+esc(oa.by||'送出太久沒回音')+'」':by?'「'+esc(by.quote||by.subject||String(by.snippet||'').slice(0,40)||RP_KIND[by.kind]||'')+'」':'回音')+
      '改成「'+esc(ocLabel(oa.s))+'」'+(by&&by.unverified?'（agent 補查的來源，程式沒讀到原文）':'')+(oa.rounds?' '+roundLink(id,oa.rounds):'')+
      '<button class="ap-undo" type="button" data-ocundo="'+escA(id)+'">不對,復原</button></div>';
    // 應徵紀錄上寫著寄出哪一份(#825):對到哪一份是 agent 判斷,附程式核對過的那一句
    var sw=r.resume;
    if(sw&&!sw.no&&f.sent_v===sw.v)h+='<div class="fm-line rp-auto">'+ic('bot')+' '+esc(mdOf(sw.at))+' agent 判斷,照「'+
      (sw.link?'<a href="'+escA(safeUrl(sw.link))+'" target="_blank" rel="noopener">'+esc(sw.quote)+'</a>':esc(sw.quote))+'」記成寄出的是「'+
      esc(resumeName(sw.v.slice(sw.v.indexOf('-')+1)))+' · '+esc(langLabel(sw.v.slice(0,sw.v.indexOf('-'))))+'」'+
      '<button class="ap-undo" type="button" data-swundo="'+escA(id)+'">不對,復原</button></div>';
    // 同一封信也對到別張卡(progress.py 分不出是哪一張,沒自動改):附原文讓他自己看、自己按結果
    rpMaybe(f).forEach(function(x){
      h+='<div class="fm-line rp-maybe">'+ic('circle-question-mark')+' 可能是這封:'+esc(RP_KIND[x.kind]||x.kind||'')+' '+esc(mmdd(x.date))+' · '+
        (x.link?'<a href="'+escA(safeUrl(x.link))+'" target="_blank" rel="noopener">'+esc(x.subject||String(x.snippet||'').slice(0,40)||'打開原文')+'</a>':esc(x.subject||x.snippet||''))+
        '<span class="n">　同一封也對到「'+esc(x.maybe.map(function(u){return cardName(jobOf(u)||u);}).join('」「'))+'」,分不出是哪一張,沒自動改;是這張就在這張卡的「結果」那一排按</span>'+
        '<button class="ap-undo" type="button" data-rpmaybe="'+escA(id)+'">知道了</button></div>';});
    var td=rpTodos(f);
    if(td.length)h+='<div class="fm-line"><span class="ap-bad">'+ic('hand')+' 要你做:'+esc(td.map(function(x){return x.todo;}).join(';'))+'</span>'+
      '<button class="ap-undo" type="button" data-rpdone="'+escA(id)+'">做好了</button></div>';
    if(items.length)h+=fold('rp:'+id,ic('mail')+' 回音 '+items.length+' 則　最新:'+esc(RP_KIND[items[0].kind]||items[0].kind||'')+' '+esc(mmdd(items[0].date))+
      (r.at?'<span class="n">　'+esc(mmdd(r.at))+' 查的</span>':''),
      // 每則回音掛來源:程式讀到原文的,或 agent 補查、程式沒讀到原文的(#807 第 1 點)
      '<ul class="rp-list">'+items.map(function(x){return '<li>'+srcTag(x.unverified?'agent 說的':'程式讀到')+' <span class="rp-k">'+esc(RP_KIND[x.kind]||x.kind||'')+'</span>'+
        esc(mmdd(x.date))+' · '+esc(x.src||'')+' · '+(x.link?'<a href="'+escA(safeUrl(x.link))+'" target="_blank" rel="noopener">'+esc(x.subject||'打開')+'</a>':esc(x.subject||''))+' '+roundLink(id,x.rounds)+
        (x.snippet?'<div class="rp-snip">'+esc(x.snippet)+'</div>':'')+
        (x.kind==='reject'&&x.reason?'<div class="rp-reason"><b>拒絕理由原文：</b>'+esc(x.reason)+'</div>':'')+'</li>';}).join('')+'</ul>',{cls:'rp-d'});
    return h;
  }
  function renderSent(arr){
    var SEC=[['offer','party-popper','Offer'],['iv','messages-square','面試中'],['wait','hourglass','等回音'],['end','archive','已結束']];
    var by={offer:[],iv:[],wait:[],end:[]};
    var hits=qHits(arr), q=searchQuery&&arr.length;
    hits.forEach(function(j){var k=SECSNAP[j.id]||secOf(FB[j.id]||{}); SECSNAP[j.id]=k; by[k].push(j);});
    var top=repliesBarHTML()+todoHTML('sent',arr)+funnelHTML(), h=q?'<h2 class="applyhd">'+tabLabel('sent')+' '+qHead(hits,arr)+'</h2>'+(hits.length?'':qNone(tabLabel('sent'))):'';
    var lb={}; SEC.forEach(function(s){lb[s[0]]=s[2];});
    if(hits.length)h+='<div class="ctlbar">'+sel('sent','狀態',[['all','全部',hits.length]].concat(['wait','iv','offer','end'].map(function(k){return [k,lb[k],by[k].length];})),sentSec)+'</div>';
    if(sentSec!=='all'&&hits.length&&!by[sentSec].length)h+='<div class="applygrp"><h2 class="applyhd">'+lb[sentSec]+' <span class="n">0</span></h2>'+
      '<p class="applyempty">這一組現在沒有卡。</p></div>';
    SEC.forEach(function(s){var list=by[s[0]]; if(!list.length||(sentSec!=='all'&&sentSec!==s[0]))return;
      h+='<div class="applygrp"><h2 class="applyhd">'+s[2]+' <span class="n">'+list.length+'</span></h2>'+
         _grouped(list,'sent-'+s[0])+'</div>';});
    if(!arr.length)h+='<div class="applygrp"><h2 class="applyhd">'+STAGE_LABEL.sent+' <span class="n">0</span></h2>'+
      '<p class="applyempty">還沒有投出去的缺。</p></div>';
    $('app').innerHTML=q?h+top:top+h; refreshAllCards(); autogrowAll($('app'));
  }
  // 成效:投出去的有多少有回音、走到面試、拿到 offer,再按「用了什麼做法」拆開看。
  // 只拆系統自己決定的東西(哪一份履歷、哪個語言、通用或客製版)跟職缺類別。
  // 樣本小,一律寫幾張裡有幾張,不只給百分比。
  function funnelHTML(){
    var sent=onPage('sent');
    if(!sent.length)return '';
    function tally(list){var t={n:list.length,reply:0,iv:0,offer:0,wait:0,ivNow:0};
      list.forEach(function(j){var f=FB[j.id]||{};
        if(replied(f))t.reply++; if(reachedIv(f))t.iv++; if(reachedOffer(f))t.offer++; if(!f.oc)t.wait++; if(f.oc==='iv')t.ivNow++;});
      return t;}
    var all=tally(sent), pct=Math.round(all.reply*100/all.n);
    // 投出到第一個回音(面試、offer 或沒錄取)隔了幾天,取中位數
    var days=[];
    sent.forEach(function(j){var f=FB[j.id]||{}, a=f.oc_at||{};
      var first=[a.iv,a.offer,a.rej].filter(Boolean).sort()[0];
      if(first&&f.sent_at){var d=Math.round((Date.parse(first+'T00:00:00')-Date.parse(f.sent_at+'T00:00:00'))/86400000);
        if(d>=0)days.push(d);}});
    days.sort(function(a,b){return a-b;});
    var DIMS=[
      // 已投出的卡照記下的實際寄出的那一份(後台算的);沒挑過履歷的算「不明」
      ['履歷',function(j){var r=shipOf(j);return r&&r.resume_id?(r.resume_name||resumeName(r.resume_id)):'不明';}],
      ['語言',function(j){var p=pickOf(j);return p?langLabel(p.lang):'不明';}],
      ['履歷檔',function(j){return (FB[j.id]||{}).custom_file?'這張自己的檔':'原始履歷檔';}],
      ['類別',function(j){return catOf(j)||'其他';}],
      ['來源平台',function(j){return j.src_plat||'不明';}]];   // 後台算的(card.platform)
    var rows=DIMS.map(function(d){
      var g={},order=[];
      sent.forEach(function(j){var k=d[1](j); if(!g[k]){g[k]=[];order.push(k);} g[k].push(j);});
      order.sort(function(a,b){return g[b].length-g[a].length;});
      return '<tr class="fn-g"><td colspan="5">'+d[0]+'</td></tr>'+order.map(function(k){var t=tally(g[k]);
        return '<tr><td>'+esc(k)+'</td><td>'+t.n+'</td><td>'+t.reply+'</td><td>'+t.iv+'</td><td>'+t.offer+'</td></tr>';}).join('');
    }).join('');
    var reasons=[];
    sent.forEach(function(j){var items=((FB[j.id]||{}).replies||{}).items||[];
      items.forEach(function(x){if(x.kind==='reject'&&x.reason)reasons.push(
        '<li><strong>'+esc(cardName(j))+' · '+esc(x.date||'日期不明')+'</strong><div>'+esc(x.reason)+'</div>'+
        (x.link?'<a class="fn-source" href="'+escA(safeUrl(x.link))+'" target="_blank" rel="noopener noreferrer">查看原文</a>':'')+
        '</li>');});
    });
    var reasonHTML=reasons.length?'<section class="fn-reasons"><h4>有理由的拒絕</h4><ul>'+reasons.join('')+'</ul></section>':'';
    return fold('funnel','投出 <b>'+all.n+'</b> · 有回音 <b>'+all.reply+'</b>（'+pct+'%）· 走到面試 <b>'+all.iv+'</b>'+
        // 走到面試的含已經面完(後來 Offer、沒錄取)的;跟下面「面試中」那一區的張數不一樣時講清楚
        (all.ivNow!==all.iv?'(現在面試中 '+all.ivNow+')':'')+
        ' · Offer <b>'+all.offer+'</b> · 還在等 <b>'+all.wait+'</b>',
      '<div class="fn-body"><table class="fn-t"><thead><tr><th></th><th>投出</th><th>有回音</th><th>走到面試</th><th>Offer</th></tr></thead>'+
        '<tbody>'+rows+'</tbody></table>'+
        (days.length?'<p class="fn-note">有回音的,投出後中位數 '+days[Math.floor((days.length-1)/2)]+' 天回（'+days.length+' 筆）。</p>':'')+reasonHTML+
      '</div>',{id:'funnel',cls:'applygrp funnel',hcls:'fn-sum'});
  }
  function renderApply(kind){
    inApplyView=true;
    var arr=onPage(kind);
    if(kind==='sent'){renderSent(arr);return;}
    // 這一頁要做什麼寫在頁首(PAGE_DESC);清單標題只寫分頁名和張數
    var t=tabLabel(kind);
    // 流水線那段說明他早就知道了,每次進來先吃掉一屏。留在 title,滑到才看得到。
    var EMPTY_HINT={prep:'還沒有卡在準備。去找工作那頁,在想做的缺按「送去準備履歷」。',
      ready:FLOW.auto_advance?'沒有卡住的卡。準備好的卡驗收一過就自動進「可以投了」。':'還沒有卡在這一階。「準備履歷」的缺產出履歷後會走到這裡。',
      ship:FLOW.auto_advance?'目前沒有可以投的卡。準備好的卡驗收一過就會自動進來。':'目前沒有可以投的卡。「待你決定」的缺通過投遞前驗收、你再按「可以投了」才會進來。'};
    // 0 張的時候先講清楚狀況,不要先畫「這一階段都過關」那種會誤導的驗收摘要。
    var h=arr.length?statusHTML(kind):'', mh='';
    // 原始履歷各版本的預覽不放在流程分頁:這些分頁在處理卡片,看原始履歷在「設定 → 你的履歷」(每份都有 👁 預覽)。
    // 答案庫只在「可投遞」這一階出現:表單就是在這一階填的,別的階段擺著是雜訊。
    if(kind==='prep')h=prepBarHTML()+prepWaitHTML()+h;
    // 待你決定:驗收總表併進 readyBarHTML 那一個開合(同一批卡不分兩處、兩種說法講)
    if(kind==='ready')h=readyBarHTML();
    // 可投遞:跑的按鈕 → 要你處理的 → 答案庫(「去答案庫看」會跳到這裡)→ 驗收總表 → 卡片
    if(kind==='ship')h=applyBarHTML()+todoHTML('ship',arr)+ansSectionHTML()+h;
    var rp=kind==='ready'?readyPassList().length:arr.length;   // 待你決定的主數字是可以送的張數
    var hits=qHits(arr), q=searchQuery&&arr.length;
    var g='<div class="applygrp"><h2 class="applyhd">'+t+' '+(q?qHead(hits,arr):'<span class="n">'+(rp<arr.length?rp+' 張可以送 · 共 '+arr.length:arr.length)+'</span>')+'</h2>'+
      (arr.length?(hits.length?_grouped(hits,kind):qNone(t)):'<p class="applyempty">'+esc(EMPTY_HINT[kind]||'還沒有')+'</p>')+
      // 先不送的那幾張(標題寫了「共 N」)收在清單最後:放在送出鈕上面,手機捲到第一張卡時它會卡在分頁列底下露半截
      (kind==='ready'?readyHeldHTML():'')+'</div>';
    // 搜尋時結果排最上面:手機上這一頁的跑、要你處理那幾塊會把清單推到畫面外,打了字看起來像沒反應
    $('app').innerHTML=(q?g+h:h+g)+mh; refreshAllCards(); autogrowAll($('app'));
    ansApplyFilter();
  }

  // 篩選控制項長一樣、排同一列、永遠看得到(找工作區那四個、面試準備那兩個都是它)。
  // 按下去開自己畫的選單,不用自己做開合狀態(以前那個「點一下才展開的面板」就是多出來的狀態)。
  function sel(name,label,items,cur,text){
    var now=text?[cur,text]:items.filter(function(o){return String(o[0])===String(cur);})[0]||items[0];
    CTL_ITEMS[name]=items;
    return '<button type="button" class="ctl" data-ctl="'+name+'">'+
      '<span class="ctl-k">'+label+'</span>'+
      '<span class="ctl-v">'+esc(now[1])+'</span>'+
      '<span class="ctl-caret">'+ic('chevron-down')+'</span></button>';
  }

  // ---- 🎤 面試準備(資料在看板的 bank,格式與規則見 docs/interview-bank.md;寫入只走 interview_bank.apply) ----
  // 投遞流程的最後一站。三層各放各的,畫面也照這三層分:
  //   面試(一張記成面試中/Offer 的卡):什麼時候面、怎麼面、在哪(bank.rounds)。清單照下一場的時間排。
  //   這場的題目(bank.links):照出處分區,我被問過 → 這家考過 → 別家考過 → 預想的,查到的跟猜的一眼分得開。
  //   題目本身(bank.items):題面只放對方怎麼問,考點、準備材料、逐字稿各一欄;題目上不寫哪一家、不寫出處。
  // 題庫那一籤照走到哪一站排:還沒答 → 答過第一輪 → 磨合中 → 定案(上場照念)。畫面不顯示內部題號。
  var BANK=D.bank||null, ivQuery='', IVPICK={}, _ivHay={};
  function ivItem(id){var l=(BANK&&BANK.items)||[];for(var i=0;i<l.length;i++)if(l[i].id===id)return l[i];return null;}
  // 面試時間:bank.rounds = {卡片 id: [{at:'2026-10-23T15:00', how:'現場', where, note}]},照時間排好
  var IV_HOWS=['現場','電話','視訊','AI 錄影','筆試','其他'];
  function ivRounds(id){return ((BANK&&BANK.rounds)||{})[id]||[];}
  function ivToday(){var d=new Date(); return d.getFullYear()+'-'+('0'+(d.getMonth()+1)).slice(-2)+'-'+('0'+d.getDate()).slice(-2);}
  // 還沒面的第一輪(當天的也算還沒面完);全都過了回 null
  function ivNext(id){var t=ivToday(); return ivRounds(id).filter(function(r){return r.at.slice(0,10)>=t;})[0]||null;}
  function ivWhen(r){var d=new Date(r.at.slice(0,10)+'T00:00'), wd='日一二三四五六'.charAt(d.getDay());
    return mmdd(r.at.slice(0,10))+'（'+wd+'）'+(r.at.length>10?' '+r.at.slice(11,16):'')+' '+r.how;}
  // 這一步只接上一步做完的:已投遞、而且他在那張卡上記成「🗣 面試中」或「🎉 Offer」的公司才會出現。
  // 題庫裡有沒有它的題不算數(他的話:「理論上要上步驟處理完才會跳這步」)。
  // 排序:下一場最近的在最上面;還沒記時間的接在後面;全部面完的放最後(最近面的先)
  function ivCmp(a,b){var na=ivNext(a), nb=ivNext(b), ra=ivRounds(a), rb=ivRounds(b);
    if(na||nb)return !na?1:!nb?-1:na.at.localeCompare(nb.at);
    if(!ra.length||!rb.length)return (ra.length?1:0)-(rb.length?1:0);
    return rb[rb.length-1].at.localeCompare(ra[ra.length-1].at);}
  function ivJobIds(){return onPage('iv').map(function(j){return j.id;}).sort(ivCmp);}
  // 題目跟面試之間只有一種關係:bank.links = {卡片 id: {題目 id: {k:'prep'|'asked', src, cite, why}}}。
  // src 是這題為什麼出現在這場(出處),跟題目本身分開記:同一題在 A 場是我被問過、在 B 場可能只是預想的。
  var IV_SRC=[['me','我被問過','你在這場實際被問到的'],['this','這家考過','查到別人面這家被問過,有出處'],
    ['other','別家考過','查到別人面別家同類職缺被問過,有出處'],['guess','預想的','沒查到出處,從職缺內容推的或常見題']];
  function ivSrcName(s){for(var i=0;i<IV_SRC.length;i++)if(IV_SRC[i][0]===s)return IV_SRC[i][1];return s;}
  var IVVIEW='iv', IVOPEN='';   // 頁籤(面試/題庫)、打開的是哪一場;只是這台裝置的方便
  try{IVVIEW=localStorage.getItem('iv_view')||'iv'; IVOPEN=sessionStorage.getItem('iv_open')||'';}catch(e){}
  function ivSetView(v,open){IVVIEW=v; IVOPEN=open||''; try{localStorage.setItem('iv_view',v); sessionStorage.setItem('iv_open',IVOPEN);}catch(e){}}
  function ivLinks(){return (BANK&&BANK.links)||{};}
  // 一筆關聯的現行樣子;舊資料('asked' 字串、note)跟 interview_bank.norm_link 同一套補法
  function ivLink(job,qid){var v=(ivLinks()[job]||{})[qid]; if(!v)return null; if(typeof v==='string')v={k:v};
    var k=v.k==='asked'?'asked':'prep'; return {k:k,src:v.src||(k==='asked'?'me':'guess'),cite:v.cite||'',quote:v.quote||'',why:v.why||v.note||''};}
  function ivJobsOf(qid){var L=ivLinks(); return Object.keys(L).filter(function(j){return L[j][qid]&&jobOf(j)&&!removed(j);});}
  // 共有:題目上 shared=true,每一場面試自動帶上(不用一場一場勾);追問跟著原題。跟 interview_bank.shared_ids 同一套。
  function ivSharedIds(){var top={}, its=(BANK&&BANK.items)||[]; its.forEach(function(it){if(it.shared&&!it.parent)top[it.id]=1;});
    return its.filter(function(it){return top[it.id]||top[it.parent];}).map(function(it){return it.id;});}
  function ivIsShared(id){return ivSharedIds().indexOf(id)>=0;}
  // 這一場看到的那一題:有「這場版」就把這場寫了的那幾欄換掉(題目本身不複製)
  function ivEff(job,id){var it=ivItem(id); if(!it)return null; var v=(ivLinks()[job]||{})[id], ov=v&&typeof v==='object'?v.ov:null;
    return ov?Object.assign({},it,{b:ov.b&&ov.b.length?ov.b:it.b,focus:ov.focus||it.focus,ask:ov.ask||it.ask,ref:ov.ref||it.ref,_ov:true}):it;}
  function ivVariantJobs(qid){var L=ivLinks(); return Object.keys(L).filter(function(j){return L[j][qid]&&L[j][qid].ov&&jobOf(j)&&!removed(j);});}
  function ivQsOf(job){var ids=Object.keys(ivLinks()[job]||{}).filter(function(q){return ivItem(q);});
    ivSharedIds().forEach(function(q){if(ids.indexOf(q)<0)ids.push(q);}); return ids.map(function(q){return ivEff(job,q);});}
  // 已經結束(沒錄取、沒下文…)但記過題目的那幾場:收在下面,題目被問過的紀錄還看得到
  function ivEndedIds(){var live=ivJobIds(), all=Object.keys(ivLinks()).concat(Object.keys((BANK&&BANK.rounds)||{}));
    return all.filter(function(id,i){return all.indexOf(id)===i&&live.indexOf(id)<0&&jobOf(id)&&!removed(id);}).sort(ivCmp);}
  function ivName(id){var j=jobOf(id); if(!j)return id;
    return cardName(j).replace(/（[^（）]*）\s*$/,'').replace(/\[([^\]]+)\]\([^)]*\)/g,'$1').replace(/\*\*/g,'').trim();}
  function ivPlain(h){return String(h||'').replace(/<[^>]+>/g,'').replace(/&nbsp;/g,' ').replace(/&lt;/g,'<').replace(/&gt;/g,'>').replace(/&amp;/g,'&');}
  // 長度:一段裡有中日韓文字,就照原本的算法數非空白字元,每秒 BANK.cps 個(預設 4.2;使用者的語速是照這個算法量的,
  // 不能改);整段沒有中日韓文字(英文等用空白分字的語言)才數單字,每秒 BANK.wps 個(預設 2.5,約每分鐘 150 字)。
  // 以前英文稿也數字元,一個字母算一個字,時間估成好幾倍。
  var IV_CJK=/[\u3040-\u30ff\u3400-\u9fff\uf900-\ufaff\uac00-\ud7af]/;
  var IV_DIV=/^\s*──────\s*$/gm;   // 單獨一行:一句話版本和完整版的分界(interview_bank.DIVIDER)
  function ivLen(s){s=String(s).replace(IV_DIV,'');
    return IV_CJK.test(s)?{c:s.replace(/\s/g,'').length,w:0}:{c:0,w:(s.match(/\S+/g)||[]).length};}
  function ivAdd(a,b){return {c:a.c+b.c, w:a.w+b.w};}
  function ivLenText(n){return [n.c?n.c+' 字':'', n.w?n.w+' words':''].filter(Boolean).join(' + ')||'0 字';}
  function ivClock(sec){sec=Math.round(sec);var m=Math.floor(sec/60),s=sec%60;return m+':'+(s<10?'0':'')+s;}
  function ivSecs(n){return n.c/((BANK&&BANK.cps)||4.2)+n.w/((BANK&&BANK.wps)||2.5);}
  // 子題按鈕:題組有 picks 就用 picks(可選「全部」);沒有 picks 但有好幾段逐字稿(60/90/180 三版、A/B 版),
  // 每段當一個版本,擇一念,一次只顯示一版、預設第一版(三版疊在一起要滑好幾屏才到按鈕)
  function ivPicks(it){if(it.picks&&it.picks.length)return {list:it.picks,ver:false};
    // 每一段都有自己的小標才算版本;沒有小標的好幾段(期望待遇的「被問目前待遇」「被追問範圍」)是要一起看的,不拆
    var out=[], n=0, name='', named=true;
    (it.b||[]).forEach(function(b){if(b[0]==='h'){name=ivPlain(b[1]).trim(); return;}
      if(!name)named=false; out.push([name,b[1].map(function(){return ++n;})]); name='';});
    return out.length>1&&named?{list:out,ver:true}:{list:[],ver:false};}
  function ivPickIdx(it){var P=ivPicks(it), k=IVPICK[it.id]; if(k==null||k>=P.list.length)k=P.ver?0:-1; return k;}
  function ivPicked(it){var P=ivPicks(it), k=ivPickIdx(it); return (k>=0&&P.list[k])?P.list[k][1]:null;}
  function ivScripts(it){return (it.b||[]).filter(function(b){return b[0]==='s';});}
  // 只有一段逐字稿、或選了子題,才給一個總長;好幾段的(60/90/180 三版、A/B 版)每段自己標,
  // 那多半是擇一唸,加起來沒有意義。題面寫了限時(AI 錄影每題都有)就並排標出來,念起來超過就標紅:
  // 限時題的稿子太長,常常是到了錄影當下才發現要臨時砍一段。
  function ivDurInfo(it){var keep=ivPicked(it), sc=ivScripts(it), n={c:0,w:0}, k=0, lim=it.lim||0;
    if(!sc.length)return {t:lim?'限 '+ivClock(lim):'',over:false};
    if(!keep&&sc.length>1)return {t:sc.length+' 段'+(lim?'／限 '+ivClock(lim):''),over:false};
    sc.forEach(function(b){b[1].forEach(function(p){k++; if(!keep||keep.indexOf(k)>=0)n=ivAdd(n,ivLen(p));});});
    var s=ivSecs(n);
    return {t:'≈'+ivClock(s)+(lim?'／'+ivClock(lim):''),over:!!lim&&Math.round(s)>lim};}
  function ivDurHTML(it,cls){var d=ivDurInfo(it);
    return d.t?'<span class="'+cls+(d.over?' over':'')+'" data-ivdur="1"'+(d.over?' title="照你的語速念會超過限時"':'')+'>'+d.t+'</span>':'';}
  // 逐字稿段落跨圍欄連續編號,PICK 的段落編號就是這個。
  // 逐字稿段落裡 ![說明](fig:檔名) 顯示成資料夾 figures/ 裡的圖;「| a | b |」加一行「|---|---|」開頭的連續行畫成表格(格子裡的 `字` 顯示成 code),其餘照原樣。
  function ivSegHTML(p){
    var L=String(p).split('\n'), out=[], i=0, row=function(l){return l.trim().replace(/^\||\|$/g,'').split('|');};
    var head=function(k){return /^\s*\|/.test(L[k])&&k+1<L.length&&/^\s*\|[\s:|-]+\|\s*$/.test(L[k+1]);};
    var cell=function(c){return ivLinkify(esc(c.trim())).replace(/`([^`]+)`/g,'<code>$1</code>');};
    var div=function(l){return l.trim()==='──────';};
    var FIG=/^!\[([^\]\n]*)\]\(fig:([A-Za-z0-9][A-Za-z0-9_.-]*)\)\s*$/;
    while(i<L.length){
      var fm=FIG.exec(L[i]);
      if(fm){var fu='/api/iv/fig?f='+encodeURIComponent(fm[2]); out.push('<a href="'+fu+'" target="_blank" rel="noopener"><img class="iv-fig" src="'+fu+'" alt="'+escA(fm[1])+'"></a>'); i++; continue;}
      if(div(L[i])){out.push('<span class="iv-div" role="separator"></span>'); i++; continue;}
      if(head(i)){
        var j=i+2; while(j<L.length&&/^\s*\|/.test(L[j]))j++;
        out.push('<table class="iv-tb"><thead><tr>'+row(L[i]).map(function(c){return '<th>'+cell(c)+'</th>';}).join('')+'</tr></thead><tbody>'+
          L.slice(i+2,j).map(function(l){return '<tr>'+row(l).map(function(c){return '<td>'+cell(c)+'</td>';}).join('')+'</tr>';}).join('')+'</tbody></table>');
        i=j; continue;}
      var k=i; while(k<L.length&&!head(k)&&!FIG.test(L[k])&&!div(L[k]))k++;
      out.push(ivLinkify(esc(L.slice(i,k).join('\n')))); i=k;}
    return out.join('');}
  function ivBodyHTML(it){
    var keep=ivPicked(it), ver=ivPicks(it).ver, multi=ivScripts(it).length>1&&!ver, n=0, h='', head='';
    (it.b||[]).forEach(function(b){
      if(b[0]==='h'){if(ver)head=b[1]; else h+='<div class="iv-h">'+b[1]+'</div>'; return;}
      // 版本:沒選到的那一版連小標整段不放(按鈕上已經寫了是哪一版)
      if(ver&&keep&&keep.indexOf(n+1)<0){n+=b[1].length; head=''; return;}
      head='';
      var len={c:0,w:0}, ps='';
      b[1].forEach(function(p){n++; var on=!keep||keep.indexOf(n)>=0; if(on)len=ivAdd(len,ivLen(p));
        ps+='<p class="iv-seg'+(on?'':' off')+'" data-n="'+n+'">'+ivSegHTML(p)+'</p>';});
      h+='<div class="iv-script">'+(multi?'<div class="iv-bd">≈'+ivClock(ivSecs(len))+' · '+ivLenText(len)+'</div>':'')+ps+'</div>';
    });
    return h;}
  // 題庫文字裡的 [文字](網址) 顯示成連結(開新分頁);存的一直是純文字,編輯框改了也不會掉。傳進來的已經跳脫過。
  function ivLinkify(h){return String(h||'').replace(/\[([^\]\n<]+)\]\((https?:\/\/[^\s)"'<]+)\)/g,'<a href="$2" target="_blank" rel="noopener">$1</a>');}
  function ivPickHTML(it){var P=ivPicks(it); if(!P.list.length)return '';
    var k=ivPickIdx(it);
    return '<div class="iv-pick">'+P.list.map(function(p,i){
      return '<button type="button" class="iv-pk'+(k===i?' on':'')+'" data-ivpk="'+i+'">'+esc(p[0])+'</button>';}).join('')+
      (P.ver?'':'<button type="button" class="iv-pk'+(k<0?' on':'')+'" data-ivpk="-1">全部</button>')+'</div>';}
  // 搜尋:題目、題面、考點、涵蓋、子題、逐字稿都算。這一頁的搜尋字跟找工作區那個分開記。
  function ivHay(it){if(_ivHay[it.id])return _ivHay[it.id];
    var s=[it.t,it.cat,it.sub,ivPlain(it.ask),ivPlain(it.focus),ivPlain(it.ref)].concat((it.picks||[]).map(function(p){return p[0];}));
    (it.b||[]).forEach(function(b){s.push(b[0]==='s'?b[1].join(' '):ivPlain(b[1]));});
    var raw=s.join(' ').replace(/\s+/g,' ');
    return (_ivHay[it.id]={raw:raw,low:raw.toLowerCase()});}
  // 命中的地方不在題目上,就在題目下面帶一小段上下文,不用一題一題點開找
  function ivHitHTML(it){var q=ivQuery; if(!q||it.t.toLowerCase().indexOf(q)>=0)return '';
    var hy=ivHay(it), j=hy.low.indexOf(q); if(j<0)return '';
    var a=Math.max(0,j-12), b=Math.min(hy.raw.length,j+q.length+18);
    return '<span class="iv-hit">'+(a?'…':'')+esc(hy.raw.slice(a,j))+'<b>'+esc(hy.raw.slice(j,j+q.length))+'</b>'+
      esc(hy.raw.slice(j+q.length,b))+(b<hy.raw.length?'…':'')+'</span>';}
  // 每一題走到哪一站由題庫內容決定(有沒有原話、稿子標了定案沒),不是另外記的:[代號, 短名, 站名]
  var IV_STAGES=[['new','還沒答','還沒答'],['first','第一輪','答過第一輪，等磨'],['wip','磨合中','磨合中'],['final','定案','定案，可以上場']];
  function ivStage(it){return it.st==='ok'?'final':it.st==='wip'?'wip':(it.raw?'first':'new');}
  function ivStageShort(k){for(var i=0;i<IV_STAGES.length;i++)if(IV_STAGES[i][0]===k)return IV_STAGES[i][1];return k;}
  // 出處說明裡的網址變成連結(只顯示網域),其他字照原樣
  // 出處文字裡的網址換成「看原文↗」(面試在哪裡的網址是「開連結↗」),點了直接開那一篇
  function ivCiteHTML(c,lab){return esc(c).replace(/https?:\/\/(?:(?!&quot;)[^\s<，。;；)）])+/g,function(u){
    return '<a href="'+u+'" target="_blank" rel="noopener">'+(lab||'看原文↗')+'</a>';});}
  function ivKidsTag(ks){var todo=ks.filter(function(x){return ivStage(x)!=='final';}).length;
    return ks.length?'<span class="iv-for'+(todo?' pend':'')+'" data-ivpend="'+todo+'">追問 '+ks.length+(todo?' · '+todo+' 題還沒定案':' · 都定案')+'</span>':'';}
  function ivKidsOf(id){return BANK.items.filter(function(x){return x.parent===id;});}
  // 一題收起來一行:題目、在哪一站、多長。ctx 是畫在哪一場底下(卡片 id),題庫裡是空的。
  // 在某一場底下:點開看這場的出處(哪裡查到的、為什麼要準備),可以改出處或從這場拿掉。
  // 題庫裡:標「考過」(有一場是查到的或被問過)和用在幾場,點開才列是哪幾場。
  // kids:這一題的追問(那幾題的 parent 指到它),收在它裡面,不另外佔一行。inKids:畫在原題裡面的追問。
  // 原題的站只算原題自己的答案;追問各自有站。原題那一行寫還有幾題追問沒定案,收起來也看得到。
  // 在某一場底下算收在它裡面的那幾題,題庫裡(不收)算題庫裡所有掛它的追問。
  function ivRowHTML(it,ctx,kids,inKids){
    var stg=ivStage(it), job=ctx&&jobOf(ctx)?ctx:'', ln=job?ivLink(job,it.id):null, shared=ivIsShared(it.id), used=job||shared?[]:ivJobsOf(it.id);
    if(ln&&shared&&ln.src==='guess'&&!ln.why&&!ln.cite&&!ln.quote)ln=null;   // 只為了放這場版才有的關聯,不算出處
    var real=used.filter(function(j){return ivLink(j,it.id).src!=='guess';});
    var ks=kids||(job||inKids?[]:ivKidsOf(it.id));
    var todo=ks.filter(function(x){return ivStage(x)!=='final';}).length;
    var sum='<span class="iv-t">'+esc(it.t)+ivHitHTML(it)+'</span>'+
      '<span class="iv-meta">'+(shared?'<span class="iv-for share">'+ic('handshake')+' 共有</span>':'')+(it._ov?'<span class="iv-for ov">這場版</span>':'')+
      (real.length?'<span class="iv-for real">考過</span>':'')+(used.length?'<span class="iv-for">用在 '+used.length+' 場</span>':'')+
      ivKidsTag(ks)+
      '<button type="button" class="iv-st st-'+stg+'" data-ivstage="'+escA(it.id)+'" title="改這一題自己走到哪一站(追問各自有站)">'+esc(ivStageShort(stg))+' ▾</button>'+ivDurHTML(it,'iv-dur')+'</span>';
    var foot=ln?'<div class="iv-foot iv-srcfoot"><div class="iv-cite"><b>出處</b>'+esc(ivSrcName(ln.src))+(ln.cite?' · '+ivCiteHTML(ln.cite):'')+'</div>'+
        (ln.quote?'<div class="iv-cite iv-quote"><b>原文</b>'+esc(ln.quote).replace(/\n/g,'<br>')+'</div>':'')+
        (ln.why?'<div class="iv-cite"><b>為什麼準備</b>'+esc(ln.why)+'</div>':'')+
        (shared?'':'<div class="iv-foot-acts"><button type="button" class="iv-rm" data-ivlink="'+escA(it.id)+'" data-ivjob="'+escA(job)+'" data-ivkind="">從這場拿掉</button></div>')+'</div>'
      :shared&&!job&&ivVariantJobs(it.id).length?'<div class="iv-foot"><span class="iv-foot-k">有自己版本的場次</span>'+ivVariantJobs(it.id).map(function(j){
        return '<button type="button" class="rchip" data-ivopen="'+escA(j)+'">'+esc(ivName(j))+'</button>';}).join('')+'</div>'
      :used.length?'<div class="iv-foot"><span class="iv-foot-k">用在</span>'+used.map(function(j){
        return '<button type="button" class="rchip" data-ivopen="'+escA(j)+'">'+esc(ivName(j))+' · '+esc(ivSrcName(ivLink(j,it.id).src))+'</button>';}).join('')+'</div>':'';
    var ask=it.ask?'<div class="iv-ask">'+ivLinkify(it.ask)+'</div>':'';
    var focus=it.focus?'<div class="iv-focus"><b>考點</b>'+ivLinkify(it.focus)+'</div>':'';
    var ref=it.ref?'<div class="iv-focus"><b>準備材料</b>'+ivLinkify(it.ref)+'</div>':'';
    var more=kids&&kids.length?'<div class="iv-kids"><div class="iv-co">會被追問'+(todo?' · '+todo+' 題還沒定案':'')+'</div>'+ivListHTML(kids,ctx,null,true)+'</div>':'';
    // 單獨列出來的追問(題庫、或原題不在這場):標是哪一題的追問
    var pa=it.parent&&!inKids?ivItem(it.parent):null, up=pa?'<p class="iv-up">↳ 追問自「'+esc(pa.t)+'」</p>':'';
    var ej=' data-ivjob="'+escA(job)+'"';
    // 共有題:「改共有版」改的是全部面試共用的那一份;「只改這場」只換這場的那幾欄,不複製題目
    var multi=!shared&&job&&ivJobsOf(it.id).length>1;
    var vari=job&&(shared||multi)?'<button type="button" class="iv-ghost" data-ivvar="'+escA(it.id)+'"'+ej+'>'+ic('pencil')+' 只改這場</button>'+
      (it._ov?'<button type="button" class="iv-ghost" data-ivvarclr="'+escA(it.id)+'"'+ej+'>↩ 還原成共有版</button>':''):'';
    var shbtn=it.parent?'':'<button type="button" class="iv-ghost'+(shared?' on':'')+'" data-ivshare="'+escA(it.id)+'" data-ivshareto="'+(shared?0:1)+'" title="'+
      (shared?'取消共有:各場不再自動帶上這題':'共有:每一場面試都自動帶上這題')+'">'+(shared?ic('handshake')+' 共有中 · 取消':ic('handshake')+' 設為共有')+'</button>';
    var edit='<button type="button" class="iv-ghost" data-ivedit="'+escA(it.id)+'"'+ej+'>'+(shared?ic('pencil')+' 改共有版':ic('pencil')+' 編輯')+'</button>'+vari+
      (it.parent?'':'<button type="button" class="iv-ghost" data-ivkid="'+escA(it.id)+'"'+ej+'>＋ 加一題追問</button>')+shbtn;
    var body;
    if(it.st==='todo'){
      body=up+ask+focus+ref+
        '<p class="iv-empty">'+(stg==='first'?'第一輪答過了，磨成定案就把逐字稿寫進來。':'還沒寫逐字稿。')+'</p>'+
        '<div class="iv-acts"><button type="button" class="iv-read" data-ivedit="'+escA(it.id)+'"'+ej+'>'+ic('pencil')+' 寫逐字稿</button>'+
        (it.parent?'':'<button type="button" class="iv-ghost" data-ivkid="'+escA(it.id)+'"'+ej+'>＋ 加一題追問</button>')+shbtn+'</div>'+more+foot;
    } else {
      // 題面跟題目一樣(「學經歷自我介紹。」)就不再摺一次
      if(ivPlain(it.ask).replace(/[。？?！!\s]/g,'')===it.t.replace(/[。？?！!\s]/g,''))ask='';
      body=up+ivPickHTML(it)+'<div class="iv-acts"><button type="button" class="iv-read" data-ivread="1">'+ic('book-open')+' 大字讀稿</button>'+edit+'</div>'+
        '<div class="iv-say">'+ivBodyHTML(it)+'</div>'+
        (ask||focus||ref?fold('ivq:'+it.id,'題面、考點與準備材料','<div class="iv-q">'+ask+focus+ref+'</div>',{cls:'iv-qf'}):'')+more+foot;
    }
    return fold('iv:'+(job||'')+':'+it.id,sum,'<div class="iv-body">'+body+'</div>',{cls:'ivrow',attr:' data-iv="'+escA(it.id)+'" data-ivjb="'+escA(job)+'"'+(it.parent?' data-ivpa="'+escA(it.parent)+'"':'')});
  }
  // 面試清單一場一行:是哪個缺、下一場什麼時候怎麼面、幾題(定案幾題)。按了進那一場。
  function ivWhenLine(id){var n=ivNext(id), rs=ivRounds(id);
    return n?ivWhen(n):rs.length?'面完了 · '+ivWhen(rs[rs.length-1]):'還沒記面試時間';}
  function ivJobRowHTML(id){var qs=ivQsOf(id), fin=qs.filter(function(it){return ivStage(it)==='final';}).length;
    var off=(FB[id]||{}).oc==='offer'?'<span class="iv-for real">'+ic('party-popper')+' Offer</span>':'';
    var row='<button type="button" class="iv-jrow" data-ivopen="'+escA(id)+'"><span class="iv-t">'+esc(ivName(id))+
      '<span class="iv-when'+(ivNext(id)?' on':'')+'">'+(ivNext(id)?ic('calendar')+' ':'')+esc(ivWhenLine(id))+'</span></span>'+
      '<span class="iv-meta">'+off+'<span class="iv-cnt" title="定案:稿子磨好、可以上場照念">'+qs.length+' 題'+(qs.length?' · '+fin+' 題定案可上場':'')+'</span></span>'+
      '<span class="iv-go">'+ic('chevron-right')+'</span></button>';
    // 還沒記面試時間的:列旁邊一顆「記時間」,就地記(跟那一場頁面上的「記一輪面試時間」同一個視窗),不用先點進去找
    if(ivNext(id)||ivRounds(id).length)return row;
    return '<div class="iv-jw iv-box">'+row+'<button type="button" class="iv-ghost iv-addt" data-ivround="'+escA(id)+'" data-ivat="">'+ic('calendar')+' 記時間</button></div>';}
  // 這一場什麼時候面:一輪一行(面完的變淡),每行可改;沒記就一行字加一顆「記一輪」
  function ivRoundsHTML(id){var rs=ivRounds(id), t=ivToday();
    return '<div class="iv-rounds">'+(rs.length?rs.map(function(r){var past=r.at.slice(0,10)<t;
      return '<div class="iv-round'+(past?' past':'')+'"><div class="iv-round-x"><span class="iv-round-t">'+ic('calendar')+' '+esc(ivWhen(r))+(past?' · 面完了':'')+'</span>'+
        (r.where?'<span class="iv-round-w">'+ivCiteHTML(r.where,'開連結↗')+'</span>':'')+(r.note?'<span class="iv-round-w">'+esc(r.note)+'</span>':'')+'</div>'+
        '<button type="button" class="iv-ghost" data-ivround="'+escA(id)+'" data-ivat="'+escA(r.at)+'" aria-label="改這一輪">'+ic('pencil')+'</button></div>';}).join('')
      :'<p class="iv-empty">還沒記面試時間。</p>')+
      '<div class="iv-round-acts"><button type="button" class="iv-ghost" data-ivround="'+escA(id)+'" data-ivat="">＋ 記一輪面試時間</button>'+
      '<button type="button" class="iv-ghost" data-ivsheet="'+escA(id)+'">'+ic('file-text')+' 預覽、匯出面試資料</button></div></div>';}
  // 這一場在面什麼:職缺原頁、地點/門檻/薪資、agent 讀 JD 寫的摘要。不放改結果的按鈕(結果在已投出那張卡上記)。
  // 投遞日、記成面試中的日子不放:準備面試用不到(2026-10-20 他:「誰 care 它被遞進來的日期」)
  function ivJobHeadHTML(id){
    var j=jobOf(id), s=(j&&j.sum)||{};
    var ok=function(x){return x&&!_EMPTY.test(String(x).trim());};
    var rows=[['這個缺要什麼','bar'],['公司在做什麼','co']].filter(function(r){return ok(s[r[1]]);});
    var sum=rows.length?'<div class="sum">'+rows.map(function(r){return '<div class="sr"><span class="srk">'+r[0]+summaryMark(j,r[1],s[r[1]])+'</span><span class="srv clamp c2" title="點一下看全文">'+esc(s[r[1]])+'</span></div>';}).join('')+'</div>'
      :'<p class="iv-empty">這張卡還沒有 JD 摘要。</p>';
    var link=/^https?:/.test(id)?'<a class="jd-link" href="'+escA(id)+'" target="_blank" rel="noopener">看職缺原頁<span class="jd-go">↗</span></a>':'';
    var off=(FB[id]||{}).oc==='offer'?'<span>'+ic('party-popper')+' Offer</span>':'';
    return ivRoundsHTML(id)+'<div class="iv-job">'+(off||link?'<div class="iv-job-st">'+off+link+'</div>':'')+(j?factsLine(j):'')+sum+'</div>';}
  // 共有那一區:每場都有的題放最上面。沒有共有題時留一句說明加一顆鈕,看得到這個功能、隨時能加。
  function ivSharedGrpHTML(job,sh,n){
    var add='<button class="ctl-act" type="button" data-ivshpick="1">＋ 加入共有</button>';
    if(!sh.length)return '<div class="iv-srcgrp iv-sharedgrp"><h3 class="iv-srch">'+ic('handshake')+' 共有 <span class="n">0</span><span class="iv-srcd">'+
      '每一場都會被問的題(自我介紹、期望待遇…)設成共有,每一場自動帶上,改一次全部更新</span></h3><div class="ctlbar">'+add+'</div></div>';
    return '<div class="iv-srcgrp iv-sharedgrp"><h3 class="iv-srch">'+ic('handshake')+' 共有 <span class="n">'+n+'</span><span class="iv-srcd">'+
      '每一場都會帶上,改一次全部更新。這場想講得不一樣,點題目裡的「只改這場」</span></h3>'+ivGroupedHTML(sh,job,sh)+
      '<div class="ctlbar">'+add+'</div></div>';}
  // 一場的頁面:什麼時候面、在面什麼,接著這場的題目照出處分區(查到的在前、猜的在後),區裡再照大類
  function ivJobPageHTML(id){var qs=ivQsOf(id), h='';
    var sh=qs.filter(function(it){return ivIsShared(it.id);}); qs=qs.filter(function(it){return !ivIsShared(it.id);});
    var nsh=sh.filter(function(it){return !it.parent;}).length, total=qs.length+sh.length;
    var here={}; qs.forEach(function(it){here[it.id]=1;});
    // 追問跟著原題放在原題那一區(出處各自寫在自己底下),所以每一區的題數 = 這區的原題 + 收在它們裡面的追問
    h=ivSharedGrpHTML(id,sh,nsh)+h;
    IV_SRC.forEach(function(s){var l=qs.filter(function(it){return ivLink(id,it.id).src===s[0];});
      var tops={}; l.forEach(function(it){if(!(it.parent&&here[it.parent]))tops[it.id]=1;});
      var n=Object.keys(tops).length; if(!n)return;
      n+=qs.filter(function(it){return it.parent&&tops[it.parent];}).length;
      h+='<div class="iv-srcgrp" data-ivsrcgrp="'+s[0]+'"><h3 class="iv-srch">'+esc(s[1])+' <span class="n">'+n+'</span>'+
        '<span class="iv-srcd">'+esc(s[2])+'</span></h3>'+ivGroupedHTML(l,id,qs)+'</div>';});
    return '<div class="ctlbar"><button class="ctl-act" type="button" data-ivopen="">'+ic('arrow-left')+' 所有面試</button></div>'+
      '<h2 class="iv-ptitle">'+esc(ivName(id))+'</h2>'+ivJobHeadHTML(id)+
      '<div class="applygrp"><h2 class="applyhd">這場的題目 <span class="n">'+total+'</span></h2>'+
      (total?h:'<p class="applyempty">還沒有題目。按「＋ 從題庫加題」勾，或寫一題新的。</p>')+
      '<div class="ctlbar"><button class="ctl-act" type="button" data-ivpick="'+escA(id)+'">＋ 從題庫加題</button>'+
      '<button class="ctl-act" type="button" data-ivnew="'+escA(id)+'">＋ 寫一題新的</button></div></div>';}
  // 從題庫加題:搜尋＋勾選,勾了就記成這場要準備(出處先記預想的,點開那題可以改)、取消就拿掉
  function ivPickListHTML(job,q){q=(q||'').trim().toLowerCase();
    var list=BANK.items.filter(function(it){return !q||ivHay(it).low.indexOf(q)>=0;}), out='';
    ivCats(list).forEach(function(c){
      var l=list.filter(function(it){return (it.cat||'其他')===c;}); if(!l.length)return;
      out+='<div class="iv-co">'+esc(c)+'</div>'+l.map(function(it){var ln=ivLink(job,it.id);
        var sh=ivIsShared(it.id);
        return '<label class="iv-pkrow"><input type="checkbox" data-ivpkq="'+escA(it.id)+'"'+(ln||sh?' checked':'')+(sh?' disabled':'')+'>'+
          '<span class="iv-t">'+esc(it.t)+'</span><span class="iv-st st-'+ivStage(it)+'">'+esc(ivStageShort(ivStage(it)))+'</span>'+ivKidsTag(ivKidsOf(it.id))+
          (sh?'<span class="iv-for share">'+ic('handshake')+' 共有,自動帶上</span>':ln?'<span class="iv-for">'+esc(ivSrcName(ln.src))+'</span>':'')+'</label>';}).join('');});
    return out||'<p class="applyempty">沒有題目提到「'+esc(q)+'」。</p>';}
  function ivOpenPicker(job){
    modal('<div class="rzm-box iv-picker" data-ivpkjob="'+escA(job)+'"><button class="rzm-x" type="button">'+ic('x')+' 完成</button>'+
      '<h3>加題到「'+esc(ivName(job))+'」</h3><input class="cfg-in" id="ivpk-q" placeholder="搜題目／答案" autocomplete="off">'+
      '<div id="ivpk-list">'+ivPickListHTML(job,'')+'</div></div>','');}
  // 加入共有:搜尋＋勾選,勾了就是共有(每一場自動帶上)、取消就拿掉。追問不單獨列,跟著原題。
  function ivSharePickHTML(q){q=(q||'').trim().toLowerCase();
    var list=BANK.items.filter(function(it){return !it.parent&&(!q||ivHay(it).low.indexOf(q)>=0);}), out='';
    ivCats(list).forEach(function(c){var l=list.filter(function(it){return (it.cat||'其他')===c;}); if(!l.length)return;
      out+='<div class="iv-co">'+esc(c)+'</div>'+l.map(function(it){
        return '<label class="iv-pkrow"><input type="checkbox" data-ivshq="'+escA(it.id)+'"'+(it.shared?' checked':'')+'>'+
          '<span class="iv-t">'+esc(it.t)+'</span><span class="iv-st st-'+ivStage(it)+'">'+esc(ivStageShort(ivStage(it)))+'</span>'+ivKidsTag(ivKidsOf(it.id))+'</label>';}).join('');});
    return out||'<p class="applyempty">沒有題目提到「'+esc(q)+'」。</p>';}
  function ivOpenSharePicker(){
    modal('<div class="rzm-box iv-picker" data-ivshbox="1"><button class="rzm-x" type="button">'+ic('x')+' 完成</button>'+
      '<h3>'+ic('handshake')+' 哪些題每一場都要帶上</h3><p class="cfg-help">勾了就是共有:每一場面試自動有這題,改一次全部更新。</p>'+
      '<input class="cfg-in" id="ivsh-q" placeholder="搜題目／答案" autocomplete="off"><div id="ivsh-list">'+ivSharePickHTML('')+'</div></div>','');}
  function ivListHTML(list,ctx,kids,inKids){return '<div class="ivlist">'+list.map(function(it){return ivRowHTML(it,ctx,(kids||{})[it.id],inKids);}).join('')+'</div>';}
  // 大類順序照 bank.cats,題庫裡有但 cats 沒列的接在後面(不會有題目因為大類拼錯就消失)
  function ivCats(list){var cs=(BANK.cats||[]).slice();
    list.forEach(function(it){var c=it.cat||'其他'; if(cs.indexOf(c)<0)cs.push(c);}); return cs;}
  // 照「在問你什麼」排:大類、小類(你做過的事一件一區)照題庫裡出現的順序。
  // all:判斷追問要不要收進原題用的整批(一場的全部題目);原題也在這批裡,追問就收進原題、不另佔一行。
  // 題庫和搜尋傳 []:一題一行不收(每一題算在自己那一站),追問點開標「追問自哪一題」
  function ivGroupedHTML(list,ctx,all){var out='', ids={}, kids={};
    (all||list).forEach(function(it){ids[it.id]=1;});
    (all||list).forEach(function(it){if(it.parent&&ids[it.parent])(kids[it.parent]=kids[it.parent]||[]).push(it);});
    var top=list.filter(function(it){return !(it.parent&&ids[it.parent]);});
    ivCats(top).forEach(function(c){var l=top.filter(function(it){return (it.cat||'其他')===c;}); if(!l.length)return;
      var subs=[], by={}; l.forEach(function(it){var x=it.sub||''; if(!by[x]){by[x]=[];subs.push(x);} by[x].push(it);});
      subs.forEach(function(x){out+='<div class="iv-co">'+esc(c)+(x?' · '+esc(x):'')+'</div>'+ivListHTML(by[x],ctx,kids);});});
    return out;}
  function renderIv(){
    inApplyView=true;
    if(!BANK)BANK=D.bank={cats:[],items:[]};
    var items=BANK.items||[], q=ivQuery, live=ivJobIds(), ended=ivEndedIds(), h='';
    // 兩個頁籤:面試(一場一行,點進那一場)、題庫(全部題目照走到哪一站)
    var shList=items.filter(function(it){return ivIsShared(it.id);});
    h+='<div class="iv-tabs"><button type="button" class="rchip'+(IVVIEW!=='bank'&&IVVIEW!=='share'?' on':'')+'" data-ivview="iv">面試 <b>'+(live.length+ended.length)+'</b></button>'+
      '<button type="button" class="rchip'+(IVVIEW==='share'?' on':'')+'" data-ivview="share" title="共有題:每一場面試都會帶上的題(自我介紹、期望待遇…)">每場都帶的共有題 <b>'+shList.filter(function(it){return !it.parent;}).length+'</b></button>'+
      '<button type="button" class="rchip'+(IVVIEW==='bank'?' on':'')+'" data-ivview="bank">題庫 <b>'+items.length+'</b></button></div>';
    if(q){
      // 搜尋:公司名對到的面試、題目或答案對到的題目,一起列
      var cos=live.concat(ended).filter(function(id){return ivName(id).toLowerCase().indexOf(q)>=0;});
      var hits=items.filter(function(it){return ivHay(it).low.indexOf(q)>=0;});
      h+='<div class="ctlbar"><button class="ctl-act" data-ivclr="1">'+ic('x')+' 清掉搜尋「'+esc(q)+'」</button></div>';
      if(cos.length)h+='<div class="applygrp"><h2 class="applyhd">面試 <span class="n">'+cos.length+'</span></h2><div class="ivlist">'+cos.map(ivJobRowHTML).join('')+'</div></div>';
      if(hits.length)h+='<div class="applygrp"><h2 class="applyhd">題目 <span class="n">'+hits.length+'</span></h2>'+ivGroupedHTML(hits,'',[])+'</div>';
      if(!cos.length&&!hits.length)h+='<div class="emptytab">沒有面試、題目或答案提到「'+esc(q)+'」。<br><button class="rchip clr" data-ivclr="1">清掉搜尋</button></div>';
    } else if(IVVIEW==='share'){
      // 共有:每一場都會帶上的題集中在這裡複習和修改;各場想講得不一樣,進那一場點「只改這場」
      h+='<p class="iv-sharenote">這裡是<b>每一場面試都會有</b>的題。改這裡,所有面試一起更新;某一場想講得不一樣,進那一場點題目裡的「只改這場」,不用複製題目。</p>'+
        '<div class="ctlbar"><button class="ctl-act" type="button" data-ivshpick="1">＋ 加入共有</button>'+
        '<button class="ctl-act" type="button" data-ivnew="1" data-ivnewshared="1">＋ 新增共有題</button></div>'+
        (shList.length?ivGroupedHTML(shList,'',shList):'<div class="emptytab">還沒有共有題。把每場都會被問的(自我介紹、期望待遇、可上班日…)加進來,之後每一場自動帶上。</div>');
    } else if(IVVIEW!=='bank'){
      if(IVOPEN&&(live.indexOf(IVOPEN)>=0||ended.indexOf(IVOPEN)>=0))h+=ivJobPageHTML(IVOPEN);   // 打開過的那一場已經不在這一頁的清單(面試中、已結束的面試都不是):回清單,不然籤上 0 張、頁面還開著它
      else{
        if(IVOPEN)ivSetView(IVVIEW,'');
        // 面完了、還沒記結果的排到最後,一場下面一排結果鈕(跟已投出卡上同一套,點了就記);題目和紀錄照樣點那一列進去
        var isDone=function(id){return !ivNext(id)&&ivRounds(id).length>0;}, up=live.filter(function(id){return !isDone(id);}), dn=live.filter(isDone);
        h+=live.length?(up.length?'<div class="ivlist">'+up.map(ivJobRowHTML).join('')+'</div>':'')+
          (dn.length?'<h2 class="applyhd">面完了,記結果 <span class="n">'+dn.length+'</span></h2><p class="applyempty">記過的面試時間都過了,還在等結果。公司回了就在這裡記;要再面一輪,記下一輪的時間,它就回到上面。</p><div class="ivlist">'+dn.map(function(id){
            // 結果那一排跟那一場同一個框:以前掛在框外,看起來像下一張卡的按鈕
            return '<div class="iv-box">'+ivJobRowHTML(id)+'<div class="iv-oc" data-fid="'+escA(id)+'">'+ivOcHTML(id)+'</div></div>';}).join('')+'</div>':'')
          :'<p class="applyempty">還沒有在面試的公司。有公司約你面試時，到「已投出」把那張卡記成「面試中」，那一場就會出現在這裡。</p>';
        if(ended.length)h+=fold('ivended','已結束的面試 <span class="n">'+ended.length+'</span>','<p class="applyempty">結果已經定了(例如沒錄取、你婉拒),不用再準備;題目和被問過的紀錄留著給你回頭查。</p><div class="ivlist">'+ended.map(ivJobRowHTML).join('')+'</div>',{cls:'applygrp',hcls:'applyhd'});
      }
    } else {
      // 題庫:流水線一站一列、預設收起;點開那一站才列題目。題庫是空的就只講怎麼開始(面試那一籤照樣看得到)
      if(!items.length)h+='<div class="emptytab">題庫還是空的。把你被問過、或覺得會被問的題目加進來,'+
        '寫好逐字稿、磨到定案,面試前在這裡照著唸。<br><button class="ctl-act" type="button" data-ivnew="1">＋ 新增第一題</button></div>';
      else h+='<div class="ctlbar"><button class="ctl-act" type="button" data-ivnew="1">＋ 新增題目</button></div>';
      if(items.length)IV_STAGES.forEach(function(st,i){var list=items.filter(function(it){return ivStage(it)===st[0];});
        h+=fold('ivst:'+st[0],'<span class="ivst-n">'+(i+1)+'</span>'+esc(st[2])+' <span class="n">'+list.length+'</span>',
          list.length?ivGroupedHTML(list,'',[]):'<p class="applyempty">這一站現在沒有題目。</p>',
          {cls:'applygrp ivstage',hcls:'applyhd',attr:' data-ivst="'+st[0]+'"'});});
    }
    $('app').innerHTML=h;
  }
  // 搜尋框只有頁首那一個:在這一頁打的字只搜題庫,切回找工作區換回那邊的字
  function syncQ(){var qi=$('q'); if(!qi)return; var want=active==='iv'?ivQuery:searchQuery;
    if((qi.value||'').trim().toLowerCase()!==want)qi.value=want;
    qi.placeholder=active==='iv'?'搜題目／答案…':'搜職缺／公司／理由…';}
  // 大字讀稿:錄影、視訊時照著唸。手動捲(他不要會自己滾的提詞機),字級自己調,
  // 碼錶看自己講了多久;題組選了子題就只放那一問的段落。字級記在這台裝置。
  var RD={fs:22,on:false,t0:0,acc:0,tick:null};
  try{RD.fs=parseInt(localStorage.getItem('iv_fs')||'22',10)||22;}catch(e){}
  function rdTime(){var el=document.querySelector('#rzmodal .rd-tm'); if(!el)return;
    el.innerHTML=ic(RD.on?'pause':'timer')+' '+ivClock(Math.floor((RD.acc+(RD.on?Date.now()-RD.t0:0))/1000));}
  function rdStop(){if(RD.on){RD.acc+=Date.now()-RD.t0;RD.on=false;} clearInterval(RD.tick); RD.tick=null;}
  function openRead(id,job){var it=job?ivEff(job,id):ivItem(id); if(!it)return;
    rdStop(); RD.acc=0;
    var P=ivPicks(it), k=ivPickIdx(it), sub=(k>=0&&P.list[k])?(P.ver?it.t+' · ':'')+P.list[k][0]:'';
    modal('<div class="rzm-box rd-box"><div class="rd-bar">'+
      '<button class="rzm-x" type="button">'+ic('x')+' 關閉</button>'+
      '<span class="rd-t">'+esc(sub||it.t)+'</span>'+
      '<span class="rd-tools"><button type="button" class="rd-b" data-rdfs="-2" aria-label="字小一點">A−</button>'+
      '<button type="button" class="rd-b" data-rdfs="2" aria-label="字大一點">A＋</button>'+
      '<button type="button" class="rd-b rd-tm" data-rdtm="1">'+ic('timer')+' 0:00</button>'+
      ivDurHTML(it,'rd-est')+'</span></div>'+
      '<div class="rd-doc" style="--rd-fs:'+RD.fs+'px">'+ivBodyHTML(it)+'</div></div>','rd');}
  document.addEventListener('click',function(e){
    var fs=e.target.closest('#rzmodal [data-rdfs]');
    if(fs){RD.fs=Math.max(16,Math.min(40,RD.fs+parseInt(fs.getAttribute('data-rdfs'),10)));
      try{localStorage.setItem('iv_fs',String(RD.fs));}catch(e2){}
      var d=document.querySelector('#rzmodal .rd-doc'); if(d)d.style.setProperty('--rd-fs',RD.fs+'px'); return;}
    if(e.target.closest('#rzmodal [data-rdtm]')){
      if(RD.on)rdStop(); else {RD.t0=Date.now(); RD.on=true; RD.tick=setInterval(rdTime,250);}
      rdTime();}
  });

  // 每一頁只放那一階段該注意的東西。
  // 找新職缺只在找職缺那幾頁;履歷另外給「正在準備」(跑準備區照它判);回報只列跟這一頁有關的。
  var DISCOVER=['none','like','meh','dislike','grow','all'];
  function scopeTop(){
    var d=DISCOVER.indexOf(active)>=0, fb=$('findbar'), cb=$('cutbar');
    if(fb)fb.style.display=d?'':'none';
    if(cb)cb.style.display=(active==='prep')?'':'none';
    renderInbox();
  }
  function overviewBase(ignoreFacet){return jobs.filter(function(j){var p=placeOf(j.id); if(!p||p==='rm')return false;
    if(justMarked[j.id])return true;
    if(!filtersOk(j)||!onTab(j.id,active))return false;
    if(!ignoreFacet&&activeFacet&&tagsOf(j).indexOf(activeFacet)<0)return false;
    if(searchQuery&&!_matchQ(j,searchQuery))return false; return true;});}
  // 還在生效的條件,一個一句(「進板 7 天內」「類別 後端」)
  function condWords(sep){return FILTERS.filter(filterOn).map(function(f){return (sep==='：'&&f.long||f.l)+sep+filterText(f);})
    .concat(activeCat!=='all'?['類別'+sep+activeCat]:[],activeFacet?['標籤'+sep+activeFacet]:[]);}
  // 常用條件存在標記的 __filters__(手機、電腦同一份):{id, n:名字, v:有設的條件, u:查不到也留著的, c:類別, f:標籤, s:排序}
  function condNow(){var v={}, u={}; FILTERS.filter(filterOn).forEach(function(f){v[f.k]=f.opts?FV[f.k]:FV[f.k].slice().sort(); if(f.opts&&FU[f.k])u[f.k]=1;});
    return {v:v,u:u,c:activeCat,f:activeFacet,s:sortBy};}
  function savedNow(){var now=JSON.stringify(condNow()); return (FB['__filters__']||[]).filter(function(x){return JSON.stringify({v:x.v,u:x.u,c:x.c,f:x.f,s:x.s})===now;})[0];}
  function useSaved(x){FILTERS.forEach(function(f){FV[f.k]=readFilter(f,(x.v||{})[f.k]);}); FU=clone(x.u||{});
    activeCat=catOrder.indexOf(x.c)>=0?x.c:'all'; activeFacet=TAGS.some(function(t){return t.name===x.f;})?x.f:'';
    if(SORTS.some(function(o){return o[0]===x.s;}))sortBy=x.s;}
  function saveCond(){
    modal('<form class="rzm-box fsave"><button class="rzm-x" type="button">'+ic('x')+' 關閉</button><h2>存成常用條件</h2><p>'+condWords(' ').map(esc).join(' · ')+'</p>'+
      '<label>名字<input id="fsave-n" class="cfg-in" maxlength="40" required value="'+escA(condWords(' ').join('・').slice(0,40))+'"></label>'+
      '<div class="cfg-row end"><button class="cfg-b go" type="submit">存起來</button></div></form>','');
    var box=$('fsave-n'); box.select(); box.focus();
    box.form.addEventListener('submit',function(e){e.preventDefault(); var n=box.value.trim(); if(!n)return;
      var list=FB['__filters__']||[], old=list.filter(function(x){return x.n===n;})[0];   // 同名就換掉那一組
      FB['__filters__']=list.filter(function(x){return x!==old;}).concat([Object.assign({id:old?old.id:'f'+Date.now(),n:n},condNow())]);
      closeModal(); edit(['__filters__'],'存好了,之後在「常用條件」一按就套用');});}
  function overviewTagItems(base){var pool=activeFacet?overviewBase(true):base, fc={};
    pool.forEach(function(j){tagsOf(j).forEach(function(x){fc[x]=(fc[x]||0)+1;});});
    var forder=TAGS.map(function(t){return t.name;});
    var fk=forder.filter(function(x){return fc[x];}); Object.keys(fc).forEach(function(x){if(fk.indexOf(x)<0)fk.push(x);});
    return [['','全部','']].concat(fk.map(function(x){return [x,x,fc[x]];}));}
  function renderApp(){
    var y0=pageY();   // 先量:頁首一收一放,瀏覽器會自己調整捲動位置
    if(searchQuery&&!SVOPEN&&isMob()&&svEligible())SVOPEN=true;   // 手機、這幾頁、搜尋框有字就一定在搜尋層(載入、拉窄、切分頁都走這裡)
    inApplyView=false;
    var pa=$('pg-act'); if(pa)pa.innerHTML='';
    var sv=searchViewNow();
    if(sv!==SVON){SVON=sv; document.body.classList.toggle('sv',sv); applyFilterUI(); if(sv){SVY=y0; window.scrollTo(0,0);}}
    if(!sv)svLine('',false);
    scopeTop();
    syncQ();
    if(active!=='cfg')CFGAWAY=true;   // 看過別的分頁:回設定頁時重讀(renderCfg)
    if(active==='iv'){renderIv();return;}
    if(active==='rm'){renderRemoved();return;}
    if(active==='cfg'){renderCfg();return;}
    if(STAGES.indexOf(active)>=0){renderApply(active);return;}
    if(REVIEW){renderReview();return;}
    var base=overviewBase(false);
    var catCount={}; base.forEach(function(j){var _w=catOf(j);catCount[_w]=(catCount[_w]||0)+1;});
    // 篩選選單上的張數都數這一頁的卡(跟「類別」同一個範圍):以前進板、上架、應徵人數數的是整個看板,喜歡頁 16 張卻寫 913
    var pool=onPage(active);
    var nMore=0, filterSels=FILTERS.map(function(f){
      var on=filterOn(f), cards=pool.filter(function(j){return filtersOk(j,f);});   // 其他條件照樣套著數
      if(f.more&&!on){if(!pool.some(function(j){return !filterMiss(f,j);}))return ''; nMore++; if(!MOREF)return '';}
      var items;
      if(f.opts){var v=FV[f.k];
        items=f.opts.map(function(o){FV[f.k]=o[0]; return [o[0],o[1],cards.filter(function(j){return filterOk(f,j);}).length];}); FV[f.k]=v;}
      else{var n={}, miss=0; FV[f.k].forEach(function(w){if(w!=='-2')n[w]=0;});
        cards.forEach(function(j){var x=f.get(j); if(!x.length)miss++; x.forEach(function(w){n[w]=(n[w]||0)+1;});});
        items=Object.keys(n).sort(function(a,b){return n[b]-n[a]||a.localeCompare(b,'zh-Hant',{numeric:true});}).map(function(w){return [w,w,n[w]];})
          .concat([['-2','查不到',miss],['0','不限',cards.length]]);}
      return sel(f.k,f.l,items,FV[f.k],filterText(f));}).join('');
    var catItems=[['all','全部',base.length]];
    catOrder.forEach(function(c){ if(catCount[c]) catItems.push([c,(catIcon[c]||'')+c,catCount[c]]); });
    Object.keys(catCount).forEach(function(c){ if(catOrder.indexOf(c)<0) catItems.push([c,c,catCount[c]]); });
    var tagItems=overviewTagItems(base);
    var nCond=FILTERS.filter(filterOn).length+(activeCat!=='all')+!!activeFacet, anyFilter=nCond||searchQuery;
    var bl=(FB['__block__']||[]).length;
    var blk='<button class="ctl-act" data-blocklist="1" title="看封鎖了哪幾家、解除封鎖">已封鎖 '+bl+' 家</button>';
    // 手機:整排收成一顆「篩選 · 排序」(橫捲時一半在畫面外,套了什麼也看不出來),有改過的條件寫幾個;打開是直式清單
    var nSet=nCond+(sortBy!=='added'), saved=FB['__filters__']||[], cur=savedNow();
    var chips='<button type="button" class="ctlfold-b" data-ctlfold="1" aria-expanded="'+CTLFOLD+'">篩選 · 排序'+(nSet?' <b>'+nSet+'</b>':'')+'</button>'+
      '<div class="ctlbar ctl-main'+(CTLFOLD?' open':'')+'">'+
      filterSels+
      sel('cat','類別',catItems,activeCat)+
      (tagItems.length>1?sel('tag','標籤',tagItems,activeFacet):'')+
      sel('sort','排序',SORTS.map(function(x){return [x[0],x[1]];}),sortBy)+
      (nMore?'<button type="button" class="ctl-act" data-moref="1" aria-expanded="'+MOREF+'">'+(MOREF?'收起沒用到的條件':'更多條件')+'</button>':'')+
      (saved.length?sel('saved','常用條件',saved.map(function(x){return [x.id,x.n];}),cur?cur.id:'',cur?cur.n:'選一組'):'')+
      (nCond&&!cur?'<button type="button" class="ctl-act" data-fsave="1">存成常用條件</button>':'')+
      (anyFilter?'<button class="ctl-act" data-clearall="1">'+ic('x')+' 清掉條件</button>':'')+
      (bl?blk:'')+'</div>';
    var list=base.filter(function(j){return activeCat==='all'||catOf(j)===activeCat;});
    // 搜尋層上還在生效的篩選條件(搜尋層看不到篩選列,不寫出來就看不出張數是在什麼範圍數的)
    var svc=condWords(' ');
    if(sv)svLine('在'+tabLabel(active)+(searchQuery?'搜「'+searchQuery+'」'+list.length+' 張':'搜尋,共 '+list.length+' 張')+
      (svc.length?' · '+svc.join(' · '):''),svc.length>0);
    if(!list.length){
      // 空的時候要講是哪個條件造成的,並給一鍵清掉。以前只說「這一頁沒有職缺」,
      // 他會以為真的沒缺,其實是自己按了某個篩選。
      var conds=condWords('：');
      if(searchQuery)conds.push('搜尋：'+searchQuery);
      // 這一頁本來就 0 張(不是被條件篩空):不擺一排「(0)」的篩選,只留封鎖名單那一顆
      if(sv){   // 搜尋層:頁名和條件已經寫在上面那一行,這裡講為什麼是 0
        var pn=tabLabel(active), qs=searchQuery?'含「'+searchQuery+'」':'', cs=svc.length?'符合 '+svc.join('、'):'';
        $('app').innerHTML='<div class="emptytab">'+(onPage(active).length
          ?'「'+esc(pn)+'」裡沒有'+esc([qs,cs].filter(Boolean).join('、又')||'符合')+'的職缺。'+(svc.length?'<br>按上面的「清掉條件」,只用搜尋的字再找一次。':'')
          :emptyNext(active))+'</div>';
        return;}
      $('app').innerHTML=(conds.length?chips:bl?'<div class="ctlbar">'+blk+'</div>':'')+'<div class="emptytab">'+
        (conds.length?('目前的條件把這一頁篩空了：<br><b>'+conds.map(esc).join('　·　')+'</b>'+
          '<br><button class="rchip clr" data-clearall="1">清掉這些條件</button>')
         :(!jobs.length?'看板上還沒有職缺。按上面「找新職缺」的「更廣」讓 '+esc(AGENT)+' 去找,或貼自己找到的職缺網址。'+
            '<br><button class="rchip" type="button" data-openfind="1">'+ic('search')+' 打開找新職缺</button>'
           :emptyNext(active)))+'</div>';
      return;}
    var out=_grouped(list,'browse'); LASTLIST=list;
    // 出錯了:頁面有卡時也講這是什麼、該怎麼辦(以前只有空頁才有說明)
    var errHint=active==='techerr'?'<p class="applyempty">'+ic('info')+' 這些卡是被標成「出錯了」的:網址打不開、指到別的缺,或卡上的資料抓錯了。打開卡看過沒問題,按「不是出錯,放回原處」;不要了就移除。'+
      'agent 不會自己重抓。<br>哪裡錯:'+ERR_WHY.map(function(w){return [w[1],list.filter(function(j){return errWhy(j)===w[1];}).length];})
        .concat([['還沒選',list.filter(function(j){return !errWhy(j);}).length]]).filter(function(x){return x[1];})
        .map(function(x){return x[0]+' '+x[1]+' 張';}).join('、')+'</p>':'';
    if(pa)pa.innerHTML=sv?'':rvBarHTML(list);
    $('app').innerHTML=(sv?'':chips+errHint)+out; refreshAllCards(); autogrowAll($('app'));
  }
  // 這一頁空的時候講下一步(空畫面不能只寫「沒有」)
  function emptyNext(tab){
    var nm=MOOD_WORD[tab];
    if(tab==='none')return '新職缺都看完了。要更多就按上面「找新職缺」。';
    if(nm)return '「'+nm+'」是'+MOOD_HINT[tab]+'。還沒有標成「'+nm+'」的卡;在新職缺按卡上的表態就會放到這裡。'+
      '<br><button class="stage-b" type="button" data-gotab="none">去新職缺一張一張看</button>';
    if(tab==='techerr')return '沒有標成「出錯了」的卡。卡片資料抓錯、網址打不開時,按卡上的「標成出錯了」會放到這裡。';
    return '這一頁還沒有職缺。到「新職缺」看新的,或按上面「找新職缺」。';
  }
  // ---- ▶ 一張一張看:表態用的專注模式 ----
  // 他每天要一張一張看過幾百張缺。清單模式要先點開公司、再捲過一整張卡(手機上一張 ~750px、表態鈕在 575px),
  // 標完還要自己找下一張。這裡照清單同一個順序一次放一張,表態鈕黏在畫面底下,標完自動換下一張,
  // 桌機有鍵盤(1-4 表態、P 加入準備、←→ 上下一張)。卡片是同一個 cardHTML,按鈕走同一套處理器,存法完全一樣。
  // 順序在按下去那一刻定下來:標完的卡會離開這一頁,清單不能跟著重排。
  var REVIEW=null, _rvTimer=null, LASTLIST=[];
  // 可能已經關了的缺:原頁打不開、刊登超過他設的天數、死線已過(卡上 ⚠ 那幾個訊號)。一張一張看時排到最後,也可以一次收掉。
  function isRisky(j){return isDead(j)||postedTooLong(j)||deadlinePassed(j);}
  // 刊登超過幾天算可能已關:存在 jobsalvo.json,每台裝置從伺服器讀同一個設定,預設照舊 180 天。
  function riskDays(){var n=parseInt(CFG.risk_days,10); return n>0?n:180;}
  // 升級時先把這台瀏覽器舊的自訂值搬進共用設定;完成後所有裝置都只讀 jobsalvo.json。
  function migrateRiskDaysSetting(){if(CFG.risk_days_configured)return;
    var n=180; try{var old=parseInt(localStorage.getItem('sts_risk_days')||'',10); if(old>0)n=Math.min(old,3650);}catch(e){}
    fetch('/api/settings',{method:'POST',headers:{'Content-Type':'application/json'},
      body:JSON.stringify({set:{'board.risk_days':n}})}).then(function(r){return r.json().then(function(d){
        if(!r.ok||!d.ok)throw Error(d.msg||'儲存失敗'); return d;});}).then(function(){
          CFG.risk_days=n; CFG.risk_days_configured=true;
          try{localStorage.removeItem('sts_risk_days');}catch(e){}
          renderApp();
        }).catch(function(err){snack('可能已關天數搬進共用設定時沒存成：'+err.message);});}
  migrateRiskDaysSetting();
  function postedTooLong(j){var n=daysSince(j.posted_at); return n!==null&&n>riskDays();}
  function rvList(list){var g=_coOrder(list,'browse'), ids=[], late=[];
    g.cos.forEach(function(co){sortJobs(g.byCo[co]).forEach(function(j){if(!justMarked[j.id])(isRisky(j)||noSumWhy(j)?late:ids).push(j.id);});});
    return ids.concat(late);}
  function riskList(list){return list.filter(function(j){return !justMarked[j.id]&&isRisky(j)&&!(FB[j.id]||{}).app;});}
  function riskWhy(j){var r=[]; if(isDead(j))r.push('原頁打不開'); if(postedTooLong(j))r.push('掛超過 '+riskDays()+' 天'); if(deadlinePassed(j))r.push('死線已過');
    return r.join('、');}
  function rvBarHTML(list){
    var n=rvList(list).length; if(!n)return '';
    var risk=active==='none'?riskList(list):[], meh=active==='meh'?mehOld(list).filter(function(j){return !justMarked[j.id];}):[],
      like=active==='like'?likeList(list):[];
    var rmHint='沒勾的這次不移除。移除的在「已移除」,那一頁可以整批放回。';
    return '<div class="rvbar"><span class="rvbar-t'+(searchQuery?' q':'')+'">'+(searchQuery?'搜「'+esc(searchQuery)+'」 ':'')+(active==='none'?'<b>'+n+'</b> 張等你表態':esc(tabLabel(active))+' <b>'+n+'</b> 張')+'</span>'+
      (risk.length?'<button class="stage-b rv-risk" type="button" data-riskrm="1">移除 <b class="bulk-n" data-bulkn="risk">'+bulkN('risk',risk)+'</b> 張可能已關的</button>':'')+
      (meh.length?'<button class="stage-b rv-risk" type="button" data-mehrm="1">移除 <b class="bulk-n" data-bulkn="meh">'+bulkN('meh',meh)+'</b> 張放超過一個月的</button>':'')+
      (like.length?'<button class="stage-b rv-risk" type="button" data-likeprep="1">送 <b class="bulk-n" data-bulkn="like">'+bulkN('like',like)+'</b> 張去「準備履歷」</button>':'')+
      // 出錯了那一頁進去是檢查(放回原處或移除),不是表態
      '<button class="stage-b adv rv-start" type="button" data-rvstart="1">'+ic('play')+(active==='techerr'?' 一張一張檢查':' 一張一張看')+'<span class="rv-n">'+n+'</span></button>'+
      (risk.length?bulkPvHTML('risk',risk,'原頁打不開、掛超過 '+riskDays()+' 天或死線已過的。'+rmHint,function(j){return esc(riskWhy(j));},'',
        '<label class="bulk-hint">刊登超過 <input type="number" min="1" max="3650" inputmode="numeric" data-riskdays value="'+
        riskDays()+'" style="width:5em"> 天算可能已關</label>'):'')+
      (meh.length?bulkPvHTML('meh',meh,'標「普通」、進板超過一個月還沒往下走的(表態照樣留著給找缺學你的口味)。'+rmHint,function(j){return esc(addedText(j));}):'')+
      (like.length?bulkPvHTML('like',like,'想投的一次送去「準備履歷」。沒勾的留在「喜歡」;送出去的可以復原。',
        function(j){return esc(addedText(j)+(isRisky(j)?' · 可能已關('+riskWhy(j)+')':''));}):'')+'</div>';}
  // 批次動作(可能已關、放太久的普通一次移除,待你決定一次送去可以投了)按之前看得到是哪幾張:按鈕後面一個開合,一張一行打勾。
  // 取消勾的這次不動(只記在這一頁,重新整理就恢復全勾);按鈕上的張數跟著勾選變,按下去動的就是勾著的那幾張
  var BULKX={};
  var CTLFOLD=false;   // 手機上篩選那一排打開了沒(只記在這一頁)
  document.addEventListener('click',function(e){var b=e.target.closest&&e.target.closest('[data-ctlfold]'); if(!b)return;
    CTLFOLD=!CTLFOLD; b.setAttribute('aria-expanded',String(CTLFOLD));
    var bar=b.nextElementSibling; if(bar&&bar.classList.contains('ctl-main'))bar.classList.toggle('open',CTLFOLD);});
  function bulkPick(key,ids){var x=BULKX[key]||{}; return ids.filter(function(id){return !x[id];});}
  function bulkN(key,list){return bulkPick(key,list.map(function(j){return j.id;})).length;}
  function bulkSumHTML(key,list){var off=list.length-bulkN(key,list);
    return '看是哪 '+list.length+' 張'+(off?',取消勾了 '+off+' 張':',可取消勾選');}
  // lead:開合標題前面先寫的(待你決定:是哪幾家),不用打開就掃得到
  function bulkPvHTML(key,list,hint,sub,lead,extra){var x=BULKX[key]||{};
    return fold('bulk:'+key,(lead?'<span class="bulk-lead">'+lead+'</span>':'')+'<span class="bulk-k" data-bulksum="'+escA(key)+'">'+bulkSumHTML(key,list)+'</span>',
      '<p class="bulk-hint">'+esc(hint)+'</p>'+(extra||'')+'<div class="bulk-list">'+list.map(function(j){
        return '<label class="bulk-row"><input type="checkbox" data-bulkx="'+escA(key)+'" value="'+escA(j.id)+'"'+(x[j.id]?'':' checked')+'>'+
          '<span class="bulk-t">'+esc(cardName(j))+(sub?'<span class="bulk-sub">'+sub(j)+'</span>':'')+'</span></label>';}).join('')+'</div>',{cls:'bulkpv'});}
  document.addEventListener('change',function(e){var t=e.target; if(!t.matches||!t.matches('[data-riskdays]'))return;
    var old=riskDays(), parsed=parseInt(t.value,10), n=parsed>0?Math.min(parsed,3650):180;
    t.value=String(n);
    fetch('/api/settings',{method:'POST',headers:{'Content-Type':'application/json'},
      body:JSON.stringify({set:{'board.risk_days':n}})}).then(function(r){return r.json().then(function(d){
        if(!r.ok||!d.ok)throw Error(d.msg||'儲存失敗'); return d;});}).then(function(){CFG.risk_days=n; renderApp();})
      .catch(function(err){t.value=String(old); snack('可能已關天數沒存成(已改回原本的天數),請再改一次：'+err.message);});});
  document.addEventListener('change',function(e){var t=e.target; if(!t.matches||!t.matches('[data-bulkx]'))return;
    var k=t.getAttribute('data-bulkx'), x=BULKX[k]=BULKX[k]||{}; if(t.checked)delete x[t.value]; else x[t.value]=1;
    var box=[].slice.call(document.querySelectorAll('[data-bulkx="'+CSS.escape(k)+'"]')), on=box.filter(function(c){return c.checked;}).length;
    [].forEach.call(document.querySelectorAll('[data-bulkn="'+CSS.escape(k)+'"]'),function(b){b.textContent=on; var bt=b.closest('button'); if(bt)bt.disabled=!on;});
    var sm=document.querySelector('[data-bulksum="'+CSS.escape(k)+'"]');
    if(sm)sm.innerHTML='看是哪 '+box.length+' 張'+(box.length-on?',取消勾了 '+(box.length-on)+' 張':',可取消勾選');});
  // 「還好」是不上不下:進板超過一個月還停在這裡的,多半不會再回頭看了
  function mehOld(list){return list.filter(function(j){var n=daysSince(j.added); return sentOf(j.id)==='meh'&&!(FB[j.id]||{}).app&&n!==null&&n>30;});}
  // 一次收進「🗑 已移除」(放得回來):待評估的可能已關、放太久的還好、流程裡確定下架的共用這一支
  function bulkRemove(ids,what){
    rmMany(ids,today(),function(n){return '移除了 '+n+' 張'+what+'(「已移除」那一頁可以整批放回)';});
  }
  function likeList(list){return coPrepList(list).filter(function(j){return !justMarked[j.id];});}
  function likeAllToPrep(){
    var ids=bulkPick('like',likeList(LASTLIST).map(function(j){return j.id;}));
    pressAll(ids.map(function(id){return [id,null,{app:'prep'}];}),function(n){return '已把 '+n+' 張送去「準備履歷」';});
  }
  function riskRemove(){
    bulkRemove(bulkPick('risk',riskList(LASTLIST).map(function(j){return j.id;})),'可能已關的缺');
  }
  function rvStart(){
    var ids=rvList(LASTLIST); if(!ids.length){snack('這一頁沒有卡可以看');return;}
    REVIEW={ids:ids,i:0,tab:active,marked:0,noreason:false}; justMarked={}; rvSave();
    document.body.classList.add('reviewing'); renderApp(); window.scrollTo(0,0);
  }
  function rvExit(){REVIEW=null; clearTimeout(_rvTimer); rvSave(); document.body.classList.remove('reviewing'); justMarked={}; ORD2={};
    renderAll(); window.scrollTo(0,0);}
  function rvGo(d){if(!REVIEW)return; clearTimeout(_rvTimer);
    REVIEW.i=Math.max(0,Math.min(REVIEW.ids.length,REVIEW.i+d)); rvSave(); renderApp(); window.scrollTo(0,0);}
  // 看到第幾張要跨重整記住(手機切出去再回來,分頁常被系統重載):順序、位置都記在這台裝置,半天內有效。
  var RV_KEY='sts_review';
  function rvSave(){try{if(REVIEW)localStorage.setItem(RV_KEY,JSON.stringify({ids:REVIEW.ids,i:REVIEW.i,tab:REVIEW.tab,marked:REVIEW.marked,t:Date.now()}));
    else localStorage.removeItem(RV_KEY);}catch(e){}}
  function rvRestore(){try{var v=JSON.parse(localStorage.getItem(RV_KEY)||'null');
    if(!v||!Array.isArray(v.ids)||Date.now()-(v.t||0)>12*3600e3||DISCOVER.indexOf(v.tab)<0)return;
    var cur=v.ids[v.i], ids=v.ids.filter(function(id){return !!jobOf(id);}); if(!ids.length)return;
    var i=cur&&ids.indexOf(cur)>=0?ids.indexOf(cur):Math.min(v.i,ids.length);
    active=v.tab; REVIEW={ids:ids,i:i,tab:v.tab,marked:v.marked||0}; document.body.classList.add('reviewing');}catch(e){}}
  // 標完才想到要寫原因:回到剛才那張、游標放進原因那格(不會再自動換張,寫完按 → 繼續)
  function rvBackToLast(){var L=REVIEW&&REVIEW.last; if(!L)return; var k=REVIEW.ids.indexOf(L.id); if(k<0)return;
    clearTimeout(_rvTimer); REVIEW.i=k; REVIEW.last=null; rvSave(); renderApp(); window.scrollTo(0,0);
    var ta=document.querySelector('#app .rv-card .fb-t'); if(ta){try{ta.focus({preventScroll:true});}catch(e){}}}
  function rvCur(){return REVIEW&&REVIEW.ids[REVIEW.i];}
  // 訊息條的「復原」:表態放回去(順手收回的準備履歷也放回),順手加入的準備履歷用後台給的復原單收回,回到那張
  function rvUndoMood(id,prev,prepP){var f=FB[id]=FB[id]||{};
    if(prev.s)f.s=prev.s; else delete f.s;
    if(!prepP){if(prev.app)f.app=prev.app; else delete f.app;}
    if(prev.likeprep)f.likeprep=prev.likeprep; else if(!prepP)delete f.likeprep;
    if(!prev.s)delete justMarked[id];
    markDirty(id);
    if(prepP)prepP.then(function(r){if(r&&r.ok)undo(r.undo);});
    if(REVIEW){REVIEW.marked=Math.max(0,REVIEW.marked-1); REVIEW.last=null; var k=REVIEW.ids.indexOf(id); if(k>=0){rvAt(k); return;}}
    renderAll(id);}
  // 這張處理掉了(表態、加入準備、移除):停一下讓他看到按下去的樣子,再換下一張
  function rvDone(id,ms){if(!REVIEW||rvCur()!==id)return; clearTimeout(_rvTimer);
    _rvTimer=setTimeout(function(){if(REVIEW&&rvCur()===id)rvGo(1);},ms==null?600:ms);}
  // 手機:頂端只剩結束和進度,而且不黏著(以前黏在頂端,蓋住公司名,拇指也搆不到);
  // 上一張、跳過跟表態鈕一起放在黏在底下的那一段。
  // 寬螢幕:左邊是這一輪的清單,右邊是目前這張。標完才想補原因,點清單哪一列都回得去。
  function rvNavHTML(){var R=REVIEW, n=R.ids.length;
    return '<div class="rv-navrow">'+
      '<button class="stage-b rv-nav" type="button" data-rvgo="-1"'+(R.i?'':' disabled')+'>'+ic('arrow-left')+' 上一張</button>'+
      '<button class="stage-b rv-nav" type="button" data-rvgo="1"'+(R.i<n?'':' disabled')+'>跳過 '+ic('arrow-right')+'</button></div>';}
  var RV_MOOD={like:'thumbs-up',meh:'meh',dislike:'thumbs-down',grow:'trending-up'};
  function rvListHTML(){var R=REVIEW;
    var rows=R.ids.map(function(id,k){var j=jobOf(id); if(!j)return '';
      var f=FB[id]||{}, m=RV_MOOD[f.s]||'', note=String(f.n||'').trim();
      if(R.noreason&&!(m&&!note))return '';
      return '<button class="rv-row'+(k===R.i?' cur':'')+(m?' done':'')+'" type="button" data-rvat="'+k+'">'+
        '<span class="rv-row-m">'+(m?ic(m):'·')+'</span><span class="rv-row-t">'+esc(cardName(j))+'</span>'+
        (note?'<span class="rv-row-n">'+esc(note)+'</span>':'')+'</button>';}).join('');
    return '<aside class="rv-list"><label class="rv-flt"><input type="checkbox" data-rvnoreason="1"'+(R.noreason?' checked':'')+'> 只看標了沒寫原因的</label>'+
      '<div class="rv-rows">'+(rows||'<p class="rv-none">都寫了原因</p>')+'</div></aside>';}
  function rvAt(k){if(!REVIEW)return; clearTimeout(_rvTimer);
    REVIEW.i=Math.max(0,Math.min(REVIEW.ids.length,k)); rvSave(); renderApp();
    var ta=REVIEW.noreason&&document.querySelector('#app .rv-card .fb-t'); if(ta){try{ta.focus({preventScroll:true});}catch(e){}}}
  function renderReview(){
    var R=REVIEW, n=R.ids.length, id=R.ids[R.i], j=id&&jobOf(id);
    var top='<div class="rv-top"><button class="stage-b rv-x" type="button" data-rvexit="1" aria-label="結束">'+ic('chevron-left')+'<span class="rv-x-l">結束</span></button>'+
      '<span class="rv-tco">'+(j?esc(companyOf(j)):'')+'</span><span class="rv-left">還有 <b>'+Math.max(0,n-R.i)+'</b> 張</span>'+
      '<span class="rv-pos"><b>'+Math.min(R.i+1,n)+'</b> / '+n+'</span>'+
      '<span class="rv-bar"><i style="width:'+Math.round(Math.min(R.i,n)*100/n)+'%"></i></span>'+
      '<span class="rv-keys">1–4 表態 · P 加入準備 · ← → 上一張/跳過 · Esc 結束</span></div>';
    var main;
    if(!j){
      main='<div class="rv-end"><p>這一輪 <b>'+n+'</b> 張看完了'+(R.marked?',表態 '+R.marked+' 次':'')+'。</p>'+
        '<button class="stage-b adv" type="button" data-rvexit="1">回到清單</button>'+rvNavHTML()+'</div>';
    }else{
      var L=R.last&&R.last.id!==id&&jobOf(R.last.id), lastChip=L?'<button class="rv-last" type="button" data-rvlast="1">'+
        '<span class="rv-last-m">剛才 '+(RV_MOOD[R.last.s]?ic(RV_MOOD[R.last.s]):'')+'</span>'+
        '<span class="rv-last-t">'+esc(cardName(L))+'</span><b>'+ic('pen-line')+' 補原因</b></button>':'';
      var f=FB[id]||{}, where=f.app?'已進「'+({prep:'準備履歷',ready:READY_NAME,ship:'可以投了',sent:'已投出'}[f.app]||f.app)+'」':(f.rm?'已移除':'');
      main=(where?'<div class="rv-co"><span class="rv-where">'+esc(where)+'</span></div>':'')+
        lastChip+'<div class="rv-card">'+cardHTML(j)+'</div>';
    }
    $('app').innerHTML='<div class="rv">'+top+rvListHTML()+'<div class="rv-main">'+main+'</div></div>';
    if(!j)return;
    var fb=document.querySelector('#app .rv-card .card>.fb'), sv=fb&&fb.querySelector(':scope>.fb-save');
    if(sv)sv.insertAdjacentHTML('beforebegin',rvNavHTML()); else if(fb)fb.insertAdjacentHTML('beforeend',rvNavHTML());
    var ta=document.querySelector('#app .rv-card .fb-t');
    if(ta)ta.placeholder='原因(先寫再表態;標完才想補,馬上點這格)';
    var cur=document.querySelector('#app .rv-row.cur'), box=cur&&cur.parentNode;
    if(cur&&box.offsetParent&&(cur.offsetTop<box.scrollTop||cur.offsetTop+cur.offsetHeight>box.scrollTop+box.clientHeight))
      box.scrollTop=cur.offsetTop-box.clientHeight/3;
    refreshAllCards(); autogrowAll($('app'));
  }
  // 標完正要換下一張的那 0.4 秒內點了原因那格:他要補寫原因,留在這張(寫完按 → 換下一張)
  document.addEventListener('focusin',function(e){
    if(REVIEW&&e.target.closest&&e.target.closest('#app .rv-card .fb-t'))clearTimeout(_rvTimer);});
  document.addEventListener('keydown',function(e){
    if(!REVIEW||e.metaKey||e.ctrlKey||e.altKey)return;
    var t=e.target; if(t&&(/^(INPUT|TEXTAREA|SELECT)$/.test(t.tagName)||t.isContentEditable))return;
    var ov=$('rzmodal'); if(ov&&ov.style.display==='flex')return;
    var card=document.querySelector('#app .rv-card article'), k=e.key.toLowerCase();
    var mood={'1':'dislike','2':'meh','3':'grow','4':'like'}[k];   // 跟心情鈕由左到右同一個順序
    if(mood&&card){var b=card.querySelector('.fb-b[data-s="'+mood+'"]'); if(b){e.preventDefault(); b.click();} return;}
    if(k==='p'&&card){var p=card.querySelector('[data-adv="prep"]'); if(p){e.preventDefault(); p.click();} return;}
    if(k==='arrowright'||k==='j'){e.preventDefault(); rvGo(1); return;}
    if(k==='arrowleft'||k==='k'){e.preventDefault(); rvGo(-1); return;}
    if(k==='escape'&&!document.querySelector('.more-m:not([hidden])')&&!$('ctlmenu')){rvExit();}
  });
  // 設定頁有沒存的改動:切走之前先問(存好再走／放棄改動／留在這裡),不是切走之後才跳一條提示
  // 瀏覽器的上一頁、下一頁(手機的返回手勢)在看過的分頁之間走,帶回離開時的搜尋字和捲到的位置(#537)。
  // 離開一頁先把位置記在那一格,到了新的一頁才多一格;從上一頁走回來的那一格已經在了,不多加。
  history.scrollRestoration='manual';     // 位置由看板自己放:分頁是重畫的,瀏覽器量不準
  function navLeave(){history.replaceState({tab:active,q:searchQuery,y:Math.round(window.pageYOffset||0)},'');}
  function navArrive(){if((history.state||{}).tab!==active)history.pushState({tab:active,q:searchQuery,y:0},'');}
  window.addEventListener('popstate',function(e){var s=e.state, ov=$('rzmodal');
    if(!s||!TABS.some(function(t){return t[0]===s.tab;}))return;
    var open=ov&&ov.style.display==='flex', unsaved=active==='cfg'&&s.tab!=='cfg'&&CFGDIRTY;
    if(open||unsaved){                     // 人還留在這一頁:把這一格放回去,關視窗(跟按 Esc 一樣)或先問要不要存
      history.pushState({tab:active,q:searchQuery,y:Math.round(window.pageYOffset||0)},'');
      if(open)document.dispatchEvent(new KeyboardEvent('keydown',{key:'Escape',bubbles:true})); else cfgLeaveAsk(s.tab);
      return;}
    searchQuery=s.q||''; switchTab(s.tab,true); syncQ(); window.scrollTo(0,s.y||0); saveView();});
  function switchTab(k,back){if(active==='cfg'&&k!=='cfg'&&CFGDIRTY){cfgLeaveAsk(k); return;} if(!back)navLeave(); if(REVIEW){REVIEW=null; rvSave(); document.body.classList.remove('reviewing');} active=k; justMarked={}; ORD2={}; SECSNAP={}; sentSec='all'; renderTabs(); renderApp(); renderFillList(); window.scrollTo(0,0); SVY=0; saveView(); if(!back)navArrive();}   // 切分頁就停在頁頂:從搜尋層返回也回頁頂,不回上一頁捲到的位置
  // 「去看已投遞」不能只是切過去:那一頁按公司收著,剛搬過去的那張還藏在收起來的公司裡,
  // 等於點了還是看不到。切過去就把它那家打開、捲到卡上、閃一下告訴他人在這。
  function goToJob(id,k){
    var j=jobOf(id);
    if(j)FOLD['co:'+coKey(k==='sent'?coCat('sent-'+secOf(FB[id]||{})):'',companyOf(j))]=1;   // 要跟 _grouped 畫公司群組用的 key 一樣,不然那家打不開、跳不過去
    navLeave(); if(REVIEW){REVIEW=null; rvSave(); document.body.classList.remove('reviewing');}
    active=k; justMarked={}; SECSNAP={}; sentSec='all'; if(j&&searchQuery&&!_matchQ(j,searchQuery))qClear();   // 不清掉的話要去的那張被搜尋字篩掉
    renderTabs(); renderApp(); saveView(); navArrive();
    var el=document.querySelector('article[data-fid="'+CSS.escape(id)+'"]');
    if(!el){window.scrollTo(0,0);return;}
    el.scrollIntoView({block:'center'});
    el.classList.add('justhere');
    setTimeout(function(){el.classList.remove('justhere');},2400);
  }


  // 存檔只有一條路:本機 server 的 /api/save,改完自動存(防抖)。
  // 以前還有一條另外發布的路徑,為了它在這裡抄了一份文件骨架
  // (PRE/M1…SUF),必須跟 board_doc.py 那份逐字一致。artifact 不用了,骨架的
  // 單一真相回到 tools/board_doc.py 一份。
  var canSave=false, saving=false;
  var saveClient=(typeof crypto!=='undefined'&&crypto.randomUUID?crypto.randomUUID():Date.now().toString(36)+'-'+Math.random().toString(36).slice(2));
  var saveSeq=0, savePending={}, saveAccepted={}, saveReplies={}, saveNextReplies={};
  function saveOrderOlder(next,current){if(next==null||current==null)return false; next=String(next);current=String(current);
    return next.length<current.length||(next.length===current.length&&next<current);}
  function newerSavedFields(typed,seq){return Object.keys(typed).length>0&&Object.keys(typed).every(function(k){
    return Object.keys(typed[k]).every(function(f){return Object.keys(saveAccepted).some(function(n){
      return Number(n)>seq&&saveAccepted[n][k]&&Object.prototype.hasOwnProperty.call(saveAccepted[n][k],f);});});});}
  // 這個分頁自己較早那幾包(還沒回話的、或已經存好的)把 k 的 f 欄送成 v:復原單上之前的值是它,是自己蓋自己,不是別處改的
  function sentBefore(seq,k,f,v){return [savePending,saveAccepted].some(function(m){return Object.keys(m).some(function(n){
    var set=Number(n)<seq&&m[n][k]; return !!set&&Object.prototype.hasOwnProperty.call(set,f)&&sig(set[f])===sig(v);});});}
  var saveEpoch=0;   // 每成功存一次 +1;輪詢用它判斷「我拿到的伺服器狀態是不是存檔之前的舊版」
  // 存檔前的樣子。改了又改回來就等於沒改,不能只看「他碰過沒」。
  var SAVED=JSON.parse(JSON.stringify(FB));
  if(location.protocol==='http:'||location.protocol==='https:'){
    canSave=true; refreshBar();
  } else { readonly(); }  // 直接開檔案(file://)沒有 server 可存,轉唯讀
  function readonly(){$('savebar').className='savebar warn';$('savebar-lbl').textContent='此裝置無法存檔(唯讀)';}
  // 比對用的正規化字串:鍵排序,空值當成沒有。少了這個,{a:1,b:2} 跟 {b:2,a:1} 會被當成不一樣。
  function sig(v){
    if(v===null||v===undefined||v==='')return '';
    // 空物件、空陣列要跟「沒有這個欄位」一樣。不然把某個巢狀欄位拿掉之後
    // 剩一個 {} ,跟基準的「完全沒有這欄」比起來還是不一樣,那筆就永遠回不到已存。
    if(Array.isArray(v)){var el=v.map(sig).filter(function(x){return x!=='';});
      return el.length?'['+el.join(',')+']':'';}
    if(typeof v==='object'){var ks=Object.keys(v).filter(function(k){return sig(v[k])!=='';}).sort();
      return ks.length?'{'+ks.map(function(k){return k+':'+sig(v[k]);}).join(',')+'}':'';}
    return String(v);
  }
  function cardEls(id){return document.querySelector('article[data-fid="'+CSS.escape(id)+'"]');}
  function refreshCard(id){var card=cardEls(id);if(!card||!canSave)return;var stt=card.querySelector('.fb-st');if(!stt)return;
    if(saveErr&&dirty[id]){stt.className='fb-st dirty';stt.textContent='● 這筆沒存到';}   // 平常不標,自動存會處理
    else{stt.className='fb-st';stt.textContent='';}}
  function refreshAllCards(){document.querySelectorAll('article[data-fid]').forEach(function(c){refreshCard(c.getAttribute('data-fid'));});}
  function unsavedCount(){var n=0;for(var k in dirty){if(dirty[k])n++;}
    for(var p in PEND){if(PEND[p].some(function(x){return !x.sent;}))n++;}
    return n+Object.keys(WANT).length+Object.keys(savePending).length+(EVENTS.length?1:0);}
  var _okTimer=null, saveErr='';
  // 看板檔被繞過正常寫入改過(伺服器回 423 tampered):照伺服器講的原因顯示在存檔列,存檔停著,等他處理好
  var tampered='';
  function takeTampered(msg){tampered=msg||'看板檔被繞過正常寫入改過了,程式先停下來';saveErr=tampered;refreshAllCards();refreshBar();}
  // 存檔是背景的事:改完自己存,不催他、不要他按。所以這裡只做兩件事——
  // 頁首給一個安靜的狀態字,以及「只有出事的時候」才把底下那條浮出來要他處理。
  // (主流做法都是這樣:Google Docs / Notion / Linear 都沒有存檔按鈕,只有狀態,
  //  而且狀態平常安靜、存不起來才變成需要動作的東西。)
  function refreshBar(flash){var bar=$('savebar'),lbl=$('savebar-lbl');if(!canSave)return;
    var n=unsavedCount(), dk=$('savedock'), dlbl=$('savedock-lbl'), dbtn=$('save-dock');
    if(saveErr){bar.className='savebar warn';lbl.textContent=saveErr;}
    // 還有沒存進去的改動就照實寫「存檔中」:以前也寫「✓ 已存」(連顏色都一樣),狀態不是真的
    else if(n>0){bar.className='savebar dirty';lbl.innerHTML=ic('hourglass')+'存檔中';}
    // 設定頁要按儲存才算數:有沒存的改動時頁首不寫「已存」,寫「設定還沒存」,點了去設定頁
    else if(CFGDIRTY){bar.className='savebar cfgdirty';lbl.innerHTML='<button type="button" class="sb-cfg" data-gotab="cfg">設定還沒存</button>';}
    else{bar.className='savebar clean';lbl.innerHTML=ic('circle-check')+'已存';}
    if(!dk)return;
    if(_okTimer){clearTimeout(_okTimer);_okTimer=null;}
    if(saveErr){   // 唯一會浮出來的情況:存不起來。這時它是「再試一次」,不是「存檔」。
      dk.className='savedock on err';dlbl.textContent=saveErr;
      dbtn.style.display='';dbtn.textContent='再試一次';dbtn.disabled=false;}
    else dk.className='savedock';
    // 訊息條要疊在存檔條上面而不是底下,所以把存檔條量到的高度往上讓
    document.documentElement.style.setProperty('--dock-h',
      dk.classList.contains('on') ? (Math.min(dk.offsetHeight,220)+10)+'px' : '0px');
  }
  // 改完不是「碰過就算未存」,是「跟存檔前不一樣才算未存」。切到中文再切回英文,
  // 第二次比對出來一樣,那筆就不必再送。
  // 比對前先把「跟預設一樣的值」拿掉。某張卡原本沒存過版本,按一下別的版本就多一個欄位,
  // 再按回去仍然是「多一個欄位」,跟原本的空白不一樣,那筆就永遠回不到已存。
  function jobOf(id){for(var i=0;i<jobs.length;i++)if(jobs[i].id===id)return jobs[i];return null;}
  function defaultsOf(id){
    var j=jobOf(id); if(!j)return {};
    var rz=j.resume||{};
    return {lang:rz.lang||'', variant:rz.recommend||''};
  }
  function norm(id,src){
    var v=(src||{})[id]; if(!v)return '';
    if(typeof v!=='object'||Array.isArray(v))return sig(v);   // 整份就是一個值的(找缺派幾隻、封鎖名單)
    var o={},k; for(k in v)o[k]=v[k];
    var d=defaultsOf(id);
    if(o.lang&&o.lang===d.lang)delete o.lang;
    if(o.variant&&o.variant===d.variant)delete o.variant;
    return sig(o);
  }
  // 每個按鍵都會走到這裡,所以只做最便宜的事:記下哪筆跟存檔版本不一樣。
  // 以前每個鍵都把整份標記(52KB)序列化一次、重建整條分頁列、翻頁首、點亮卡片「未存」,
  // 他打字時整頁一直閃,那就是他說的「瘋狂存檔」。
  // 分頁上的數字只有心情/階段會動,打字不會,所以打字時不重建分頁列。
  function touch(id,kind){
    if(norm(id,FB)===norm(id,SAVED))delete dirty[id]; else dirty[id]=true;
    refreshBar();
    if(kind!=='text')renderTabs();
  }
  // 自動存。節奏照主流分兩種:
  //  · 按鈕(心情/階段/版本/語言):900ms,連按很多張併成一次。誤觸靠每個動作的「復原」,
  //    不是靠拖著不存。(6262664 那次把自動存拿掉,原因是誤觸語言鈕沒得反悔;
  //    那是缺復原,不是自動存的錯。)
  //  · 打字:停 2 秒才存,或離開輸入框立刻存。不在他打字打到一半時一直送。
  //  · 切到背景、關分頁:立刻送,用 keepalive——iOS 會直接回收背景分頁,
  //    這一步才是資料不會掉的保證,也是敢把打字的間隔拉長的理由。
  var _auto=null;
  function scheduleSave(ms){
    if(!canSave)return;
    clearTimeout(_auto);
    _auto=setTimeout(function(){_auto=null; if(unsavedCount()>0)doSave();},ms);
  }
  // 規矩檢查(tools/board_check.py 的 T.idle)用:還有排著(計時器)或正在送的存檔就是「忙」。
  // 沒排也沒在送、卻還有沒存的(例如存不起來),等下去也不會自己動,不算忙。
  // 檢查等它變閒再看伺服器,不再乾等固定秒數。只讀,不改任何狀態。
  // 清掉答案、按了的按鈕還在等後台回話也算
  window.__jobsalvoSaveBusy=function(){return saving||!!_auto||Object.keys(REDO_DONE).length>0||Object.keys(PEND).length>0||Object.keys(WANT).length>0;};
  function flushSave(keepalive){
    clearTimeout(_auto); _auto=null;
    if(unsavedCount()>0)doSave({keepalive:!!keepalive});
  }
  function markDirty(id,kind){
    touch(id,kind);
    scheduleSave(kind==='text'?2000:900);
  }
  // 只換一張卡,不重建整頁。整頁重建是所有跳動與焦點消失的來源:一次 40ms、
  // 把每個節點都換掉(正在打字的那格也一起),然後再靠捲動錨點把位置救回來。
  // 標心情是最常按的動作,而且規矩是「標完留在原地」(justMarked),所以它一定
  // 還在這一頁——這種情況直接換那一張就好,頁面其餘部分完全不動。
  function patchCard(id){
    if(!justMarked[id])return false;                       // 只有「留在原地」那條規矩保證得了
    if(STAGES.indexOf(active)>=0||active==='cfg'||active==='rm')return false;
    var el=document.querySelector('#app article[data-fid="'+CSS.escape(id)+'"]');
    if(!el)return false;
    var j=jobOf(id);
    if(!j)return false;
    var box=document.createElement('div'); box.innerHTML=cardHTML(j);
    var nw=box.firstElementChild; if(!nw)return false;
    el.replaceWith(nw); refreshCard(id); autogrowAll(nw);
    return true;
  }
  // 破壞性動作(移除/技術錯誤/封鎖)做完,就地跳一條可以按回去的訊息。
  // 以前要自己切到別的分頁才找得回來,等於做完就失聯。
  var _snapTimer=null;
  function snack(msg, undoFn, next, sub){
    var el=$('snack'); if(!el){el=document.createElement('div'); el.id='snack'; document.body.appendChild(el);}
    el.innerHTML=(sub?'<span class="snack-t"><b>'+esc(msg)+'</b><span class="snack-sub">'+esc(sub)+'</span></span>':'<span>'+esc(msg)+'</span>')+
      (next?'<button type="button" class="snack-next">'+esc(next.label)+'</button>':'')+
      (undoFn?'<button type="button" class="snack-undo">復原</button>':'');
    el.className='on';
    if(undoFn){el.querySelector('.snack-undo').onclick=function(){undoFn(); el.className='';};}
    if(next){el.querySelector('.snack-next').onclick=function(){next.fn(); el.className='';};}
    clearTimeout(_snapTimer); _snapTimer=setTimeout(function(){el.className='';},8000);
  }
  // 畫面有幾塊會跟著標記變:分頁數字、卡片列。
  // 一律一起畫,免得又出現「這塊變了那塊沒變」。捲動位置留著。
  function renderAll(_fid){
    var y=window.pageYOffset||document.documentElement.scrollTop;
    // 只記捲軸數字不夠:被標掉的那張卡如果在畫面上方,重畫後它消失,下面的東西整個
    // 往上跳一張卡的高度,他正在看的那張就被抽走了(他的話:「它就直接整個關起來,
    // 我旁邊不是還有在看的嗎」)。所以另外記一個看得見的錨點(畫面上第一條公司列)
    // 在視窗裡的高度,重畫後把它放回同一個高度。
    // 錨點要抓「被動到那張卡下面」的公司列。抓上面的沒有用:卡片被抽走,上面的東西
    // 本來就不會動,會動的是下面所有東西(整個往上跳一張卡的高度,他正在看的就飛走了)。
    // 記好幾個候選,因為那一列自己也可能消失(那家只剩這一個缺,標掉整列就不見)。
    var from=-1e9;
    if(_fid){var _c=document.querySelector('article[data-fid="'+CSS.escape(_fid)+'"]');
             if(_c)from=_c.getBoundingClientRect().top;}
    // 候選包含卡片本身,不是只有公司列:同一家裡面被標掉的那張如果在他正在看的那張
    // 上面,整組會往上滑,釘公司列救不到他眼睛盯著的那張卡。
    function _sel(el){return el.hasAttribute('data-k')
      ? '#app .cohead[data-k="'+CSS.escape(el.getAttribute('data-k'))+'"]'
      : '#app article[data-fid="'+CSS.escape(el.getAttribute('data-fid'))+'"]';}
    // 桌機是兩欄,他正在看的那張常常跟被標掉的那張同一排(top 一樣),所以是 >= 不是 >;
    // 被標掉的那張自己不算候選(它馬上就不見了)。
    var cands=[], hs=document.querySelectorAll('#app .cohead, #app article[data-fid]');
    for(var i=0;i<hs.length&&cands.length<8;i++){var r=hs[i].getBoundingClientRect();
      if(hs[i].getAttribute('data-fid')===_fid)continue;
      if(r.top>=from)cands.push([_sel(hs[i]), r.top]);}
    if(!cands.length){for(var i2=0;i2<hs.length&&cands.length<8;i2++){var r2=hs[i2].getBoundingClientRect();
      if(r2.bottom>0)cands.push([_sel(hs[i2]), r2.top]);}}
    // 重建會把正在打字的那格也換掉:文字本身在 FB 裡不會掉,但焦點與游標位置會。
    // 手機上就是鍵盤突然收起來、游標跳回開頭。先記下來,畫完放回去。
    var ae=document.activeElement, keep=null;
    if(ae&&(ae.tagName==='TEXTAREA'||ae.tagName==='INPUT')){
      // 它在哪一張卡、哪一條常用答案裡(答案庫的格子不在卡片裡:以前只認卡片,就對焦到第一條答案的同一格)
      var art=ae.closest?ae.closest('article[data-fid],.ansrow[data-k]'):null;
      keep={id:ae.id||'', box:art?(art.tagName==='ARTICLE'?'article[data-fid="'+CSS.escape(art.getAttribute('data-fid'))+'"]'
                                                          :'.ansrow[data-k="'+CSS.escape(art.getAttribute('data-k'))+'"]'):'',
            cls:(ae.className||'').split(' ')[0], s:ae.selectionStart, e:ae.selectionEnd};
    }
    renderTabs(); renderCuts(); renderInbox(); renderApp();
    var _fs=$('find-score'); if(_fs)_fs.innerHTML=findScoreHTML();   // 標記一變,各找法的命中數跟著變
    var _fr=$('find-rounds'); if(_fr)_fr.innerHTML=findRoundsHTML();
    window.scrollTo(0,y);
    if(keep){
      var q=keep.id?('#'+keep.id)
        :(keep.box?('#app '+keep.box+' .'+keep.cls):('.'+keep.cls));
      var fe=document.querySelector(q);
      if(fe&&fe!==document.activeElement){
        try{fe.focus({preventScroll:true});}catch(e1){}   // preventScroll:不然對焦又把頁面捲走
        try{if(fe.setSelectionRange)fe.setSelectionRange(keep.s,keep.e);}catch(e2){}
      }
    }
    for(var j=0;j<cands.length;j++){
      var el=document.querySelector(cands[j][0]);
      if(el){var d=Math.round(el.getBoundingClientRect().top-cands[j][1]); if(d)window.scrollTo(0,y+d); break;}
    }
  }
  // ---- 存檔:看板只送指令(#407 R8)----
  // 指令:{u: 哪一份, ev?: 事件, data?, set?: {欄: 值或 null}};後台套在它「現在」那一份上,回存好的樣子和每一道的復原單,
  // 復原就是把復原單原樣送回去(後台 delivery_state.restore:別處改過的欄不放回)。打字、心情這種在手上直接改的,
  // 存檔時照「跟上次存好的差哪幾欄」變成 set 指令。只送改過的欄:兩個分頁各改各的不會互相蓋掉,不用比版本、不用合併。
  // 哪幾份是清單、一條一條照哪一欄認,跟後台 delivery_state.KEYED 同一份
  var KEYED={'__ans__':'k','__inbox__':'id','__notes__':'id','__filters__':'id'};
  function fieldsOf(k,v){var key=KEYED[k], o={};
    if(key&&Array.isArray(v)){v.forEach(function(x){if(x&&x[key]!=null)o[String(x[key])]=x;}); return o;}
    if(v&&typeof v==='object'&&!Array.isArray(v))return v;
    return v==null?{}:{'*':v};}
  // a 變成 b 動到哪幾欄(空的各種寫法算一樣);沒動回 null
  function diffOf(k,a,b){var fa=fieldsOf(k,a), fb=fieldsOf(k,b), o={}, n=0;
    Object.keys(Object.assign({},fa,fb)).forEach(function(x){if(sig(fa[x])!==sig(fb[x])){o[x]=fb[x]===undefined?null:clone(fb[x]); n++;}});
    return n?o:null;}
  // 幾欄套到 v 上(跟後台 delivery_state.put 同一套):拿回後台存好的那一份時,把手上還沒送到的改動疊回去
  function putSet(k,v,set){if('*' in set)return clone(set['*']);
    var f=Object.assign({},fieldsOf(k,v));
    Object.keys(set).forEach(function(x){if(set[x]==null)delete f[x]; else f[x]=clone(set[x]);});
    return KEYED[k]?Object.keys(f).map(function(x){return f[x];}):f;}
  // 後台那一份(srv)換上來:手上比 base 多改的那幾欄疊回去
  function takeServer(k,srv,base){var mine=diffOf(k,base,FB[k]);
    if(srv===undefined||srv===null)delete SAVED[k]; else SAVED[k]=clone(srv);
    var v=mine?putSet(k,srv,mine):clone(srv);
    if(v===undefined||v===null)delete FB[k]; else FB[k]=v;
    if(norm(k,FB)===norm(k,SAVED))delete dirty[k]; else dirty[k]=true;}
  // 在手上改完一份(或幾份):存好時拿每一份的復原單(commit);edit 另外跳 msg,「復原」把復原單送回去
  function commit(keys){
    var ps=keys.map(function(k){touch(k); return new Promise(function(r){(WANT[k]=WANT[k]||[]).push(r);});});
    renderAll(); scheduleSave(0);
    return Promise.all(ps).then(function(ss){return [].concat.apply([],ss);});}
  function edit(keys,msg,next){return commit(keys).then(function(all){if(all.length)snack(msg,function(){undo(all);},next); return all;});}
  function undo(slips){(slips||[]).forEach(function(s){act(s.u,s).then(function(u){if(!u.ok)snack(u.why);});});}
  function doSave(opts){opts=opts||{};
    if(!canSave){readonly();return;}
    if(saving&&!opts.keepalive)return;   // 正在存的那包回來後會再排下一次
    var cmds=[], snaps={}, bases={}, acts=[], wants=[], forced={}, typed={};
    if(opts.keepalive)Object.keys(savePending).forEach(function(seq){Object.keys(savePending[seq]).forEach(function(k){
      forced[k]=Object.assign(forced[k]||{},savePending[seq][k]);});});
    // 在手上改過的:跟上次存好的差哪幾欄,一份一道 set 指令
    Object.keys(dirty).concat(Object.keys(WANT),Object.keys(forced)).forEach(function(k){if(k in snaps)return;
      snaps[k]=clone(FB[k]); bases[k]=clone(SAVED[k]); var set=dirty[k]?diffOf(k,SAVED[k],FB[k]):null;
      if(forced[k]){set=set||{};var now=fieldsOf(k,FB[k]); Object.keys(forced[k]).forEach(function(f){set[f]=now[f]===undefined?null:clone(now[f]);});}
      wants.push([set?cmds.length:-1,WANT[k]||[]]); delete WANT[k];
      if(set){typed[k]=set; cmds.push({u:k,set:set});} else delete dirty[k];});
    // 按了的按鈕(PEND):那張卡畫面上先不動,等後台回話
    Object.keys(PEND).forEach(function(id){PEND[id].forEach(function(x){if(x.sent)return; x.sent=true;
      if(!(id in snaps))snaps[id]=clone(FB[id]);
      acts.push([cmds.length,x]); cmds.push(Object.assign({u:id},x.cmd));});});
    // 答案改了、清掉({refill|redo: 鍵}):排在常用答案那一道後面(正在送的那一包還沒回來就先留著,不重送)
    var sentAns=[];
    if(EVENTS.length&&!INFLIGHT.length){sentAns=INFLIGHT=EVENTS; EVENTS=[];}
    cmds=cmds.concat(sentAns);
    wants.forEach(function(w){if(w[0]<0)w[1].forEach(function(r){r([]);});});
    if(!cmds.length){refreshBar();return;}
    // 確認送出之後答案改了,後台把確認作廢:回來時講一聲(看板自己不判斷,看下一步前後)
    var soon={}; if(sentAns.some(function(x){return x&&x.refill!==undefined;}))jobs.forEach(function(j){if((nextOf(j.id).view||{}).soon)soon[j.id]=1;});
    function back(){   // 沒送成:下一次再送
      if(sentAns.length){EVENTS=sentAns.concat(EVENTS); INFLIGHT=[];} acts.forEach(function(p){p[1].sent=false;});
      wants.forEach(function(w){if(w[0]>=0)w[1].forEach(function(r){r([]);});});}
    var seq=++saveSeq; savePending[seq]=typed; saving=true;
    $('save-dock').disabled=true;
    fetch('/api/save',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({cmds:cmds,client_id:saveClient,save_seq:seq}),keepalive:!!opts.keepalive})
      .then(function(r){if(r.status===403)throw new Error('agent');
        if(r.status===423||r.status===409)return r.json().then(function(j){var e=new Error('tampered');e.msg=j.msg;throw e;});
        if(!r.ok)throw new Error('http'+r.status);
        return r.json();})
      .then(function(res){delete savePending[seq]; saving=Object.keys(savePending).length>0; saveEpoch++; saveErr=''; if(sentAns.length)INFLIGHT=[];
        // 自己剛寫過伺服器,手上的版本號就不準了:版本號是內容指紋,別處改回原樣會跟存之前同號,比了以為沒變就永遠拿不回來
        srvRev=null;
        if(res.building)watchBuild();
        var cards=res.cards||{}, undos=res.undo||[], rej={}, mine={}, replyOrder=res.save_order==null?'':String(res.save_order);
        (res.rejected||[]).forEach(function(x){rej[x.i]=x.msg;});
        saveAccepted[seq]={};
        cmds.forEach(function(c,i){if(c.set&&c.set===typed[c.u]&&c.u in cards&&!rej.hasOwnProperty(i))saveAccepted[seq][c.u]=c.set;});
        // 後台存好的那幾份換上來(手上途中又改的疊回去)。跟送出去的一樣就不用重畫(重畫會把正在打字的那一格換掉)
        var moved=false;
        Object.keys(cards).forEach(function(k){if(saveOrderOlder(replyOrder,saveReplies[k]))return;
          if(replyOrder)saveReplies[k]=replyOrder;
          var was=k in snaps?snaps[k]:SAVED[k]; if(sig(was)!==sig(cards[k]))moved=true;
          takeServer(k,cards[k],was);});
        $('data-fb').textContent=JSON.stringify(FB);
        var nx0=JSON.stringify(NEXT);
        if(res.next){if(replyOrder)Object.keys(res.next).forEach(function(k){if(saveOrderOlder(replyOrder,saveNextReplies[k]))return;
          saveNextReplies[k]=replyOrder; NEXT[k]=res.next[k];});
          else NEXT=Object.assign({},NEXT,res.next);}   // 有變動的卡的新下一步(按鈕能不能按、為什麼不能)
        acts.forEach(function(p){var i=p[0], x=p[1], id=cmds[i].u, q=PEND[id]||[], j=q.indexOf(x); mine[id]=1;
          if(j>=0)q.splice(j,1); if(!q.length)delete PEND[id];
          x.done(rej.hasOwnProperty(i)?{ok:false,why:rej[i]}:{ok:true,undo:undos[i]||[]});});
        wants.forEach(function(w){if(w[0]>=0)w[1].forEach(function(r){r(undos[w[0]]||[]);});});
        // 同一格別的裝置(或 agent、程式)也改了:復原單上那一格按之前的值不是這個分頁以為的,先留這台的,「復原」換回那邊的
        var clash=[];
        cmds.forEach(function(c,i){if(!(c.u in bases)||!c.set)return;
          (undos[i]||[]).forEach(function(sl){if(sl.u!==c.u)return; var was=fieldsOf(c.u,bases[c.u]), b={}, x={}, n=0;
            Object.keys(c.set).forEach(function(f){if(f in sl.back&&sig(sl.back[f])!==sig(was[f])&&!sentBefore(seq,c.u,f,sl.back[f])){b[f]=sl.back[f]; x[f]=sl.expect[f]; n++;}});
            if(n)clash.push({u:sl.u,back:b,expect:x});});});
        if(clash.length)snack('有 '+clash.length+' 筆別的裝置或 '+AGENT+' 也改了同一格,先留你這邊的',function(){undo(clash);});
        Object.keys(soon).forEach(function(id){if(!(nextOf(id).view||{}).soon&&!mine[id]){
          var j=jobOf(id); snack('「'+cardName(j||{id:id})+'」確認之後答案改過,確認送出作廢了:重新看過再確認');}});
        refreshAllCards(); refreshBar('ok');
        if(acts.length||moved||JSON.stringify(NEXT)!==nx0)renderAll();
        if(unsavedCount()>0)scheduleSave(900);      // 途中又改的,再送一次
        else maybeReloadForServerVersion();
        // 清掉答案:後台改了常用答案和表單,拿回來才講是清掉還是刪掉
        sentAns.forEach(function(x){var f=x.redo!==undefined&&REDO_DONE[x.redo]; if(f){delete REDO_DONE[x.redo]; f(undos[cmds.indexOf(x)]||[]);}});
        // 不是按鈕帶的(直接改被擋,例如正在送出時換檔):照它講的原因說,重拿伺服器的版本
        var other=(res.rejected||[]).filter(function(x){return !acts.some(function(p){return p[0]===x.i;});});
        if(other.length){snack(other[0].msg); srvRev=null; syncFromServer();}
        if(!Object.keys(savePending).length)saveAccepted={}; })
      .catch(function(e){delete savePending[seq]; saving=Object.keys(savePending).length>0; back();
        if(e&&e.message==='tampered'){takeTampered(e.msg); return;}
        refreshAllCards();
        // 403 = 這是 AI 助理的瀏覽器在點。看板的標記只有使用者能寫,這裡講清楚不要說成「沒存到」。
        if(acts.length||sentAns.length||!newerSavedFields(typed,seq)||(e&&e.message==='agent'))
          saveErr=(e&&e.message==='agent')?'這個看板不收 agent 的寫入':'存不起來，點「再試一次」';
        if(!Object.keys(savePending).length)saveAccepted={};
        refreshBar();});}

  // 外部改動一律靠這個同步:背景 reconcile 改了卡片資料(jobs),或別的裝置/腳本改了標記(FB)。
  // 兩者都不用他重整。規則:他自己還沒存的那幾筆永遠不覆蓋,其餘跟伺服器對齊。
  // ---- 看板上的「跑」:跑準備區、找新職缺 ----
  // 按鈕叫本機伺服器啟動:準備區是 cut_tailor(agent 判版本與語言、產履歷、建可投遞包,跑完自己把卡
  // 送去「待你決定」),找缺是 find(更深/更廣/指定方向,找到的放進「🆕 待評估」)。
  // 進度跟著 /api/rev 那個小包回來,不另開一條輪詢;有東西在跑的時候改成 4 秒問一次。
  var PREP_PH={start:'準備開跑',fetching_pages:'抓取職缺頁文字',checking_links:'抓取職缺頁文字',agent:AGENT+' 判版本與語言',reconcile:'整理要寄的檔案'};
  var FIND_PH={start:'準備開跑',agent:'agent 在找',fold:'清洗:去重、硬排除、抓 JD',judge:'逐張對照你的原話判斷'};
  var FIND_MODE={deep:'更深',wide:'更廣',dir:'指定方向',both:'更深＋更廣',add:'你貼的網址'};
  // 每一種找法在找什麼(跟找新職缺那幾顆鈕的說明同一個意思)
  var FIND_HOW={deep:'挖你喜歡過的公司和同型缺',wide:'找板上還沒出現過的職能',dir:'照你給的方向',both:'挖你喜歡過的,也找板上沒出現過的職能'};
  var FIND={}, _runTimer=null, _runDone={}, findDraft='';
  var MISC={};   // 貼網址加入(add)、分類建議(suggest)的進度
  function hhmm(t){if(!t)return ''; var d=new Date(t*1000);
    return (d.getMonth()+1)+'/'+d.getDate()+' '+('0'+d.getHours()).slice(-2)+':'+('0'+d.getMinutes()).slice(-2);}
  function prepBarHTML(){
    var n=onPage('prep').length, p=PREP||{}, st='';
    if(p.running){
      var mins=p.t0?Math.max(0,Math.floor((Date.now()/1000-p.t0)/60)):0;
      st='<span class="prep-st run">'+ic('hourglass')+' 正在跑：'+esc(PREP_PH[p.phase]||p.phase)+
         (p.phase==='agent'&&p.n?'　'+(p.done||0)+'/'+p.n:'')+'　· 已 '+mins+' 分鐘</span>';
    } else if(p.phase==='done'){
      // 舊版的進度檔沒記推了幾張(ready),用「這輪張數 − 沒產出的」
      var got=(p.ready!=null)?p.ready:Math.max(0,(p.n||0)-((p.missing||[]).length));
      st='<span class="prep-st ok">'+ic('circle-check')+' 上一輪 '+hhmm(p.finished_at)+' 跑完：'+preparedTo(got)+
         (p.skipped?'，'+p.skipped+' 張沒產出（原因寫在卡上，還在「準備履歷」）':'')+
         (p.techerr?'，'+p.techerr+' 張標成「出錯了」':'')+((p.missing&&p.missing.length)?'，'+p.missing.length+' 張沒產出來':'')+'</span>';
    } else if(p.phase==='incomplete'){
      st='<span class="prep-st bad">'+ic('triangle-alert')+' 上一輪部分完成：'+esc(p.msg||'有卡片這一輪沒判到，仍留在「準備履歷」。')+'</span>'+'<button class="cfg-b" type="button" data-showlog="prep">看紀錄</button>';
    } else st=phaseSt(p,'prep');
    return '<div id="prepbar" class="prepbar'+(p.running?' run':'')+'">'+
      (p.running?'':runNHTML('prep',n))+
      '<button class="stage-b adv prep-go" data-prep="1" type="button"'+((p.running||!n)?' disabled':'')+
      ' title="'+AGENT+' 讀每張的 JD 判履歷版本與語言,再整理要寄的檔案,跑完'+(FLOW.auto_advance?'驗收過就自動進「可以投了」':'自己送去「待你決定」')+'">'+
      (p.running?'準備履歷中…':ic('play')+' 準備這 '+runNOf('prep',n)+' 張')+'</button>'+
      // 一顆主鈕(這一次),旁邊一個開關(以後都自動,寫目前是關的):兩個都會讓這幾張開始,長得不一樣才分得出
      (!p.running&&prepWaiting().length&&!FLOW.auto_prep?'<button class="sw-b" type="button" role="switch" aria-checked="false" data-autoprep="1"><span class="sw" aria-hidden="true"></span>以後新進的也自動準備<span class="sw-st">關</span></button>':'')+
      st+autoBarHTML('prep')+runCtlHTML('prep',p)+pvBtn('prep')+'</div>';
  }
  // 準備履歷這一階會不會自己開始,整個看板只在這裡講一次(卡上只寫這張等產履歷,分頁籤、首頁不再另外講):
  // 自動準備沒開就在這裡給打開的那一顆;開了但有卡自動不會接(打開之前就在這裡、試過一次沒成功、上一輪沒產出),照原因分開講
  function prepWaitHTML(){
    var all=onPage('prep'), wait=all.filter(function(j){return !rzBuilt(j);}).length, man=prepWaiting().length;
    if(!wait)return '';
    var why=PREP.running?'正在準備':
      !man?'自動準備接著會一起做完':
      FLOW.auto_prep?prepWhyHTML(wait-man):
      '按上面的「準備」才會開始';
    return '<div class="stbar wait"><b>'+wait+' 張還沒準備履歷</b> · '+why+'</div>';
  }
  // 各原因各寫幾張、各給各的做法,加起來等於還沒準備的張數(auto:自動準備會接的)。
  // 只有「打開之前就在這裡」的叫他按「準備」(或交給自動);試過一次、上一輪沒產出的,原因各張不一樣(職缺關了、網址指到別的缺…),
  // 重新準備多半同一個結果,指到各張卡上的原因,不一律叫他按
  function prepWhyHTML(auto){
    var old=autoOld('prep').length, card=':原因寫在各張卡上,不能用的按卡上的「標成出錯了」或移除';
    var rows=[[auto,'自動準備接著會一起做完',''],
      [old,'是打開自動準備之前就在這裡',':按上面的「準備」,或「開自動前就在的 '+old+' 張也交給自動」'],
      [prepWhyIds('tried').length,'是自動試過一次沒成功',card],
      [prepWhyIds('note').length,'是上一輪沒產出',card]].filter(function(r){return r[0]>0;});
    return rows.map(function(r){return (rows.length>1?r[0]+' 張':'都')+r[1]+r[2];}).join(' · ');
  }
  // 打開「設定 → 自動流程 → 有新卡要準備就自動準備履歷」,這一頁還沒開始的也一起交給它(跟「開自動前就在的 N 張也交給自動」同一件事)。
  // 存設定的做法跟合併公司一樣:設定頁有沒存的改動先擋,不然會連他還沒按儲存的改動一起存進去
  function autoPrepOn(){
    if(CFGDIRTY){snack('設定頁有改動還沒存,先存或放棄再打開自動準備',null,{label:'去設定頁',fn:function(){switchTab('cfg');}}); return;}
    snack('打開自動準備中…');
    cfgLoad(function(){
      cfgSet('flow.auto_prep',true);
      cfgSave(false).then(function(){
        FLOW.auto_prep=true;   // 跟剛存好的設定一樣;後台存設定時已經把這一階現有的卡記成「之前就在這裡的」
        // 背景正好在同步時,要等它跑完再讀一次存好之後的狀態;讀不到就照實說,不拿舊狀態交接
        return syncFromServer(false,true).then(function(){
          var A=FB['__auto__'], take=autoOld('prep');
          if(!A||!take.length){renderAll(); snack('自動準備打開了(設定 → 自動流程可以關)'); return;}
          A.skip=(A.skip||[]).filter(function(i){return take.indexOf(i)<0;});
          renderAll(); edit(['__auto__'],'自動準備打開了,這 '+take.length+' 張也交給它(設定 → 自動流程可以關)');
        },function(){
          renderAll(); snack('自動準備已打開,但這頁現有的卡還沒交給它;稍後按頁頂「開自動前就在的 N 張也交給自動」');
        });
      }).catch(function(err){snack('沒打開('+err.message+'),再按一次;一直不行就到「設定 → 自動流程」打開');});
    });
  }
  // 可投遞那一頁最上面:讓 agent 填表單(填好停在送出前)、送出已核准的。跟跑準備區同一個形狀。
  // 整批填表會填的、確認過可以送的:照下一步(fillable:投遞狀態准「讓 agent 填」;send:確認過的檢查清單)
  function applyBarHTML(){
    var ship=onPage('ship'), n=ship.filter(function(j){return !!nextOf(j.id).fillable;}).length,
      r=ship.filter(function(j){return nextOf(j.id).send===null;}).length, p=APPLY||{}, st='', what=p.stage==='submit'?'送出':'填表',
      // 待確認的答案擋的是「確認送出」:填表不會停在那一題(agent 自己推論填上),「送出已確認的」送的卡答案都確認過了,所以這兩顆照常是主要按鈕
      go='stage-b adv', ks={};
    ship.forEach(function(j){if(nextOf(j.id).fillable&&ownAsk(j))nextOf(j.id).ask.forEach(function(k){ks[k]=1;});});
    var ask=Object.keys(ks).length;
    if(p.running)st='<span class="prep-st run">'+ic('hourglass')+' '+AGENT+' 正在'+(p.stage==='submit'?'送出':'填')+(p.which?':'+esc(p.which):'')+
      (p.n>1?'　'+(p.done||0)+'/'+p.n:'')+'　· 已 '+minsOf(p)+' 分鐘</span>';
    else if(p.phase==='done'||(p.phase==='failed'&&p.results)){var rs=p.results||[], ok=rs.filter(function(x){return x.ok;}).length;
      st='<span class="prep-st '+(ok===rs.length?'ok':'bad')+'">上一輪'+what+'('+hhmm(p.finished_at)+'):'+ok+'/'+rs.length+' 張成功'+
        (ok<rs.length?',沒成功的原因寫在卡上':'')+'</span>';}
    else st=phaseSt(p,'apply');
    return '<div id="applybar" class="prepbar'+(p.running?' run':'')+'">'+
      (p.running?'':runNHTML('apply',n))+
      '<button class="'+go+'" data-applyrun="fill" type="button"'+((p.running||!n)?' disabled':'')+
      ' title="'+AGENT+' 用它自己的瀏覽器把表單填好,停在送出前;你看過再按卡上的「確認送出」">'+
      (p.running&&p.stage!=='submit'?AGENT+' 填表中…':ic('play')+' 讓 '+AGENT+' 填表單('+runNOf('apply',n)+' 張)')+'</button>'+
      (r&&!p.running?'<button class="'+go+'" data-applyrun="submit" type="button">'+ic('play')+' 送出已確認的('+r+' 張)</button>':'')+
      (ask&&!p.running?'<span class="ap-hint">送出前要先確認 '+ask+' 條答案</span>':'')+st+autoBarHTML('ship')+runCtlHTML('apply',p)+pvBtn('apply')+'</div>';
  }
  function refreshApplyUI(){
    var b=$('applybar'); if(b){var x=document.createElement('div'); x.innerHTML=applyBarHTML(); b.replaceWith(x.firstElementChild);}
    renderTabs();
  }
  function refreshPrepUI(){
    var b=$('prepbar'); if(b){var x=document.createElement('div'); x.innerHTML=prepBarHTML(); b.replaceWith(x.firstElementChild);}
    renderTabs();
  }
  // 每一個會派 agent 的流程,跑著的時候都有這一組:⏸ 暫停(agent 停在原地,開著的頁面不動)、▶ 繼續、⏹ 停止。
  // 每一個派 agent 的流程都有暫停/繼續/停止。四處共用這一份,不各做一套。
  // 會收工的流程(p.graceful,目前是找新職缺):第一次按停止只停 agent、做完的收下;收工中再按一次才強制停。
  function runCtlHTML(kind,p){
    if(!p||!p.running)return '';
    if(p.finishing)return '<span class="runctl"><span class="prep-st">'+ic('hourglass')+' 收工中:把做完的收下</span>'+
      '<button class="stage-b" type="button" data-runctl="'+kind+':stop" data-force="1">'+ic('square')+' 強制停止</button></span>';
    // 正在送出時沒有暫停(伺服器也擋):凍在按下送出的半路,他查不到送出去沒有(#308)
    var noPause=kind==='apply'&&p.stage==='submit';
    return '<span class="runctl">'+(p.paused?'<span class="prep-st bad">'+ic('pause')+' 暫停中</span>'+
      '<button class="stage-b" type="button" data-runctl="'+kind+':resume">'+ic('play')+' 繼續</button>':
      noPause?'':'<button class="stage-b" type="button" data-runctl="'+kind+':pause">'+ic('pause')+' 暫停</button>')+
      '<button class="stage-b" type="button" data-runctl="'+kind+':stop"'+(p.graceful?' data-graceful="1"':'')+'>'+ic('square')+' 停止</button></span>';
  }
  // 「跑幾張」:每個派 agent 的流程最上面那排都有同一格,自己打數字,空著就是全部;主按鈕的張數邊打邊變。
  // 每一個派 agent 的流程都能選跑幾張;特定職缺在卡片 ⋯ 的「只跑這張」。
  // 預設一律是全部,不記上次打的;張數自己打數字,不是一長串下拉。
  // 只記在這一頁的記憶體裡,讓重畫畫面時不會清掉;重新整理就回到全部。
  var RUNN={};
  function runN(kind){return +RUNN[kind]||0;}
  function runNOf(kind,total){var n=runN(kind), v=n&&n<total?n:total;
    return '<span data-runn-n="'+kind+'" data-total="'+total+'">'+v+'</span>';}
  function runNInput(kind,max,ph,label){
    var cur=runN(kind);
    return '<input class="runn" type="number" inputmode="numeric" min="1"'+(max?' max="'+max+'"':'')+
      ' data-runn="'+kind+'" placeholder="'+escA(ph)+'" aria-label="'+escA(label)+'" value="'+(cur||'')+'">';
  }
  // 框上緣掛一個看得到的「跑幾張」:只有灰色的「全部 N 張」時看起來像唯讀的標籤,不像可以改的欄位
  function runNHTML(kind,total){return total<2?'':'<label class="runn-w"><span class="runn-k" aria-hidden="true">跑幾張</span>'+
    runNInput(kind,total,'全部 '+total+' 張','跑幾張,空著是全部')+'</label>';}
  function likedAny(){return Object.keys(FB).some(function(k){var s=(FB[k]||{}).s; return s==='like'||s==='grow';});}
  function minsOf(p){return p.t0?Math.max(0,Math.floor((Date.now()/1000-p.t0)/60)):0;}
  // 四個執行列(準備、填表、找缺、查應徵進度)上一輪沒東西可跑/沒跑成/停掉/按了停止那幾種:一張表,各列只差字(冒號全形半形照原樣)
  function phaseSt(p,kind){
    var w={prep:['：','上一輪沒東西可跑：','上一輪跑到一半停掉了，沒跑完。可以再按一次。','要跑'],
           apply:[':','上一輪沒東西可跑:','上一輪跑到一半停掉了,沒跑完。可以再按一次。','要跑'],
           research:['：','上一輪沒有找：','上一輪跑到一半停掉了，沒跑完。可以再按一次。'],
           replies:[':','上一輪沒東西可查:','上一輪查到一半停掉了。可以再按一次。','要查']}[kind],
        tail=(kind==='replies'?replyRetryHTML(p):'')+'<button class="cfg-b" type="button" data-showlog="'+kind+'">看紀錄</button>';
    if(p.phase==='nothing')return '<span class="prep-st">'+w[1]+esc(p.msg||'')+'</span>';
    if(p.phase==='failed')return '<span class="prep-st bad">'+ic('circle-x')+' 上一輪沒跑成'+w[0]+esc(p.msg||'')+'</span>'+tail;
    if(p.phase==='died')return '<span class="prep-st bad">'+ic('triangle-alert')+' '+w[2]+'</span>'+tail;
    if(p.phase==='stopped')return '<span class="prep-st">'+ic('square')+' 上一輪你按了停止。'+w[3]+'再按一次。</span>';
    return '';}
  function findWhat(p){return (FIND_MODE[p.mode]||'')+(p.mode==='dir'&&p.direction?'「'+p.direction+'」':'');}
  function findTally(p){
    var add='進看板 '+(p.added||0)+' 張，在「新職缺」', n=p.dropped||0, by=p.dropped_by, agent=0;
    if(p.found==null)return add;
    if(!p.found&&p.timeup)return '這輪沒找到，可以把時間放寬';
    if(by)Object.keys(by).forEach(function(k){if(goneSide(k)==='agent')agent+=by[k];});
    return '找到 '+p.found+' 張、丟掉 '+n+' 張'+(n&&by?'(照你的設定 '+(n-agent)+'、agent 說的 '+agent+')':'')+'、'+add+(p.over?'；另有 '+p.over+' 張超過「跑幾張」沒判':'');
  }
  function findTook(p){
    if(p.took==null)return '';
    var m=Math.round(p.took/60);
    return ' · 跑了'+(m<1?'不到 1':' '+m)+' 分鐘'+(p.minutes?'(上限 '+p.minutes+' 分鐘)':'');
  }
  function findWhy(p){
    return p.notes?'<div class="find-why">'+ic('bot')+' 這輪 agent 寫的交件說明:'+esc(p.notes)+'</div>':'';
  }
  // 貼網址加入的上一輪結果:放在他貼網址的這一格底下(不進回報區,他沒有要處理的)。
  // 沒加成卡的一行一張:哪一張、為什麼(agent 看到的是什麼),點名字打開那一頁自己看
  function addResultHTML(){
    // 全部加進去了不用講(跑完已經跳過通知);沒加進去的才講,一句話講完:什麼時候貼的、幾個沒加、為什麼。放三天就收
    var p=MISC.add||{}, out=p.unadded||[];
    if(p.running||p.phase!=='done'||!out.length||Date.now()/1000-(p.finished_at||0)>3*86400)return '';
    var when=new Date((p.finished_at||0)*1000), at=(when.getMonth()+1)+'/'+when.getDate()+' '+('0'+when.getHours()).slice(-2)+':'+('0'+when.getMinutes()).slice(-2);
    var head='<b>'+esc(at)+' 貼的 '+(p.n||out.length)+' 個網址,有 '+out.length+' 個沒有加進新職缺</b>:頁面上找不到那個職缺(可能已經下架,或只是職缺列表頁)。';
    // 名字照頁面標題(兩張同一個網站的標題常常一樣),旁邊附短網址分得出是哪一張;原因一行,滑上去看全文
    var short=function(u){try{var x=new URL(u), seg=x.pathname.split('/').filter(Boolean), last=seg.pop()||'';
      return x.hostname.replace(/^www\./,'')+'/'+(seg.length?'…/':'')+last+x.search;}catch(e){return u;}};
    return '<div class="add-res">'+head+fold('addres','看是哪 '+out.length+' 個','<ul class="add-out">'+out.map(function(x){
      return '<li><div class="add-top"><a href="'+escA(x.url)+'" target="_blank" rel="noopener">'+esc(x.title||short(x.url))+'</a>'+
        (x.title?'<span class="add-url">'+esc(short(x.url))+'</span>':'')+'</div><span class="add-why" title="'+escA(x.why)+'">'+esc(x.why)+'</span></li>';}).join('')+'</ul>',
      {cls:'add-list'})+'</div>';}
  function findStatusHTML(){
    var p=FIND||{};
    if(p.running)return '<span class="prep-st run">'+ic('hourglass')+' 正在找（'+esc(findWhat(p))+'）：'+esc(p.step||FIND_PH[p.phase]||p.phase)+'　· 已 '+minsOf(p)+' 分鐘'+
      (p.minutes&&!p.step?' / 最多找 '+p.minutes+' 分鐘':'')+'</span>'+runCtlHTML('research',p);
    if(p.phase==='done')return '<span class="prep-st ok">'+ic('circle-check')+' 上一輪（'+esc(findWhat(p))+'）'+hhmm(p.finished_at)+' '+
      (p.timeup?'時間到':'找完')+'：'+findTally(p)+findTook(p)+(p.msg?' · '+esc(p.msg):'')+'</span>'+findWhy(p);
    if(p.phase==='stopped')return '<span class="prep-st">'+ic('square')+' 上一輪你按了停止'+(p.graceful?':新增 '+(p.added||0)+' 筆'+
      (p.pending?',還有 '+p.pending+' 張找到沒判,下一輪先判':''):'')+'。要找再按一次。</span>';
    return phaseSt(p,'research');
  }
  // ---- 「📝 prompt」:每一顆會派 agent 出去的按鈕,旁邊都有同一顆,按下去會拿什麼去問,點開就看 ----
  // 三處(找新職缺、跑準備區、代投)共用同一顆按鈕、同一個位置、同一個彈窗,不各做一套。
  // 內容先在背景抓好放著,點開是即時的(以前是展開才去要,每次都頓一下);
  // 用看板既有的 modal() 蓋在上面,不把 8000 字塞進版面裡(以前一展開整頁被推下去)。
  var PVC={}, PVQ={}, PVOPEN=null;
  // 「這一份哪裡不是最終樣子」由伺服器隨著 prompt 一起回(note),顯示在最上面的醒目橫條。
  // 以前寫成灰字放在最底下,他看了代投那份就以為 prompt 被寫死成某一家公司。
  var PV_GROUP={
    find:{t:'找新職缺',tabs:[['find:deep','更深'],['find:wide','更廣'],['find:dir','照這個方向找'],['judge','逐張判斷']]},
    prep:{t:'準備履歷',tabs:[['prep','準備履歷']]},
    apply:{t:'幫你填表',tabs:[['apply:fill','讓 '+AGENT+' 填表單'],['apply:fix','讓 '+AGENT+' 改'],['apply:submit','送出已確認的']]},
    replies:{t:'查應徵進度',tabs:[['replies','查應徵進度']]}
  };
  function pvQuery(key){
    var p=key.split(':');
    if(key==='prep'||key==='judge'||key==='replies')return 'kind='+key;
    if(p[0]==='apply')return 'kind=apply&stage='+encodeURIComponent(p[1]);
    // 指定方向那一份會把他現在寫在框裡的那句帶進去:改了字再打開就是新的那一份
    var t=(key==='find:dir'?(findDraft||''):'');
    return 'kind=find&mode='+encodeURIComponent(p[1])+(t?'&text='+encodeURIComponent(t):'');
  }
  function pvGet(key){
    var q=pvQuery(key);
    if(PVC[key]&&PVC[key].q===q)return Promise.resolve(PVC[key]);
    if(PVQ[key]&&PVQ[key].q===q)return PVQ[key].pr;
    var pr=fetch('/api/prompt?'+q).then(function(r){return r.json();}).then(function(d){
      PVC[key]={q:q,p:d.prompt||'(空)',note:d.note||''}; delete PVQ[key]; return PVC[key];
    }).catch(function(){delete PVQ[key]; return {p:'(載入失敗,關掉再打開一次)',note:''};});
    PVQ[key]={q:q,pr:pr}; return pr;
  }
  function pvWarm(keys){   // 先抓起來放著:他點開的時候就不必等
    (window.requestIdleCallback||function(f){setTimeout(f,1200);})(function(){keys.forEach(pvGet);});
  }
  function pvBtn(group){
    return '<button class="pv-b" type="button" data-pvopen="'+group+'"'+
      ' title="這顆按鈕按下去,會拿哪些材料、叫 '+escA(AGENT)+' 做什麼" aria-label="看給 '+escA(AGENT)+' 的指示">'+ic('file-pen-line')+
      '<span class="pv-t"> 看給 '+esc(AGENT)+' 的指示</span><span class="pv-s"> 指示</span></button>';
  }
  function pvFill(key){
    pvGet(key).then(function(c){
      if(!PVOPEN||PVOPEN.k!==key)return;
      var el=$('pv-pre'); if(el){el.textContent=c.p; el.scrollTop=0;}
      var n=$('pv-note'); if(n){n.textContent=c.note||''; n.style.display=c.note?'':'none';}});
  }
  function pvModal(group,key){
    var g=PV_GROUP[group]; if(!g)return;
    key=key||g.tabs[0][0]; PVOPEN={g:group,k:key};
    var tabs=g.tabs.length>1?'<div class="pv-tabs">'+g.tabs.map(function(t){
      return '<button class="pv-tab'+(t[0]===key?' on':'')+'" type="button" data-pvtab="'+escA(t[0])+'">'+
        esc(t[1])+'</button>';}).join('')+'</div>':'';
    modal('<div class="rzm-box pv-box"><button class="rzm-x" type="button">'+ic('x')+' 關掉</button>'+
      '<div class="pv-hd"><b>'+esc(g.t)+'</b><span>會送出去的 prompt</span>'+
        '<button class="pv-copy" type="button" data-pvcopy="1">複製</button></div>'+
      tabs+'<p class="pv-note" id="pv-note" style="display:none"></p>'+
      '<pre class="pv-pre" id="pv-pre">載入中…</pre></div>','pvm');
    pvFill(key);
    pvWarm(g.tabs.map(function(t){return t[0];}));   // 同一組其他頁也先抓好,切過去不頓
  }
  // ⋯ 選單:點開、點外面關、Esc 關、一次只開一個。選單本身在卡片/公司列自己的 DOM 裡,
  // 所以裡面那幾顆照原本的處理器走,不用為了搬位置重接一次線。
  // 下面放不下(手機底下還有一條導覽列)、上面放得下,就往上開;兩邊都放不下(手機橫拿)就開在空間大的那一邊、
  // 高度只到畫面邊,裡面自己捲:一打開每一項都在畫面裡
  // 畫面下緣:釘在底下(fixed / sticky)、跟選單左右重疊的那幾條(導覽列、沒存的存檔條、讀卡的按鈕列)最上面那條的頂
  function moreFloor(m){var mr=m.getBoundingClientRect(), a=m.parentNode.getBoundingClientRect(), f=window.innerHeight;
    document.querySelectorAll('.botnav,.savedock.on,.rv-card .rv-navrow,.rv-card .fb-btns,.rv-card .card>.fb').forEach(function(b){var r=b.getBoundingClientRect();
      // 只算 ⋯ 下面的(桌機讀卡的表態列 .fb 是 sticky,平常在 ⋯ 上面,不算)
      if(r.height&&r.top>=a.bottom-1&&/fixed|sticky/.test(getComputedStyle(b).position)&&r.left<mr.right&&r.right>mr.left)f=Math.min(f,r.top);});
    return f;}
  function moreFit(m){m.classList.remove('up'); m.style.maxHeight='';
    var floor=moreFloor(m), a=m.parentNode.getBoundingClientRect(), h=m.getBoundingClientRect().height, below=floor-a.bottom-14, above=a.top-14;
    if(h<=below)return;
    if(h<=above||above>below)m.classList.add('up');
    if(h>Math.max(above,below))m.style.maxHeight=Math.max(above,below)+'px';}
  function closeMore(except){
    document.querySelectorAll('.more-m:not([hidden])').forEach(function(m){
      if(m!==except)m.hidden=true;});
  }
  document.addEventListener('click',function(e){
    var blb=e.target.closest&&e.target.closest('[data-blocklist]');
    if(blb){openBlockList(); return;}
    var gt=e.target.closest&&e.target.closest('[data-gotab]');
    if(gt){switchTab(gt.getAttribute('data-gotab')); return;}
    var mb=e.target.closest&&e.target.closest('[data-omore]');
    if(mb){e.preventDefault(); e.stopPropagation();
      var m=mb.parentNode.querySelector('.more-m');
      var willOpen=m.hidden; closeMore(m); m.hidden=!willOpen; if(willOpen)moreFit(m); return;}
    // 選了裡面某一顆:動作照舊由原本的處理器做,這裡只負責把選單收起來
    // 「改類別」還要在選單裡挑一個,選單留著
    if(e.target.closest&&e.target.closest('.more-m')){if(!e.target.closest('[data-catopen]'))closeMore(); return;}
    closeMore();
  },true);
  document.addEventListener('keydown',function(e){ if(e.key==='Escape')closeMore(); });
  // 開著的時候轉向、視窗改大小:方向和高度重算
  window.addEventListener('resize',function(){document.querySelectorAll('.more-m:not([hidden])').forEach(moreFit);});
  // 新履歷、新附件的名稱格:按 Enter 等於按旁邊的「＋ 新增」(以前 Enter 沒反應,一定要點按鈕)
  document.addEventListener('keydown',function(e){
    if(e.key!=='Enter'||e.isComposing||!e.target||!/^cfg-(rnew|anew)$/.test(e.target.id))return;
    var b=document.querySelector(e.target.id==='cfg-rnew'?'[data-cfresadd]':'[data-cfattadd]');
    if(b){e.preventDefault(); b.click();}
  });

  document.addEventListener('click',function(e){
    // 這幾顆長在 #findbar 裡(不在 #app),處理器一定要掛在 document 上。
    // 掛在 #app 上的話,「指名要找的」刪不掉、agent 開關按了沒反應。
    var _sx=e.target.closest&&e.target.closest('[data-seeddel]');
    if(_sx){var kv=_sx.getAttribute('data-seeddel'), i=kv.indexOf('|');
      seedDel(kv.slice(0,i),kv.slice(i+1)); return;}
    var _af=e.target.closest&&e.target.closest('[data-afree]');
    if(_af){e.preventDefault(); toggleAgentFree(); return;}
    var o=e.target.closest&&e.target.closest('[data-pvopen]');
    if(o){pvModal(o.getAttribute('data-pvopen')); return;}
    var t=e.target.closest&&e.target.closest('[data-pvtab]');
    if(t&&PVOPEN){
      var k=t.getAttribute('data-pvtab'); PVOPEN.k=k;
      document.querySelectorAll('#rzmodal [data-pvtab]').forEach(function(b){
        b.classList.toggle('on',b.getAttribute('data-pvtab')===k);});
      var el=$('pv-pre'); if(el)el.textContent='載入中…';
      var n0=$('pv-note'); if(n0){n0.textContent=''; n0.style.display='none';}
      pvFill(k); return;}
    if(e.target.closest&&e.target.closest('[data-pvcopy]')){
      var pre=$('pv-pre'); if(!pre)return;
      var done=function(){snack('prompt 複製好了');};
      if(navigator.clipboard&&navigator.clipboard.writeText)navigator.clipboard.writeText(pre.textContent).then(done,function(){});
      else{var r=document.createRange(); r.selectNodeContents(pre);
        var s=getSelection(); s.removeAllRanges(); s.addRange(r); try{document.execCommand('copy'); done();}catch(_e){}}
    }
  });
  // 三種找法是他自己歸納的:更深、更廣、指定方向(find.py 的 --mode)。一次只跑一輪。
  // 版面跟「跑準備區」「代投」同一個元件(.prepbar):按鈕 → 狀態 → 📝 prompt,三處長一樣、排一樣、
  // 說明一律放 title。以前這裡是另一套(摺疊面板、每個選項一行、說明文字掛旁邊),他要統一。
  // 這一條在每一頁都看得到(找缺跟哪一個分頁都沒關係),所以預設收成一行,
  // 跟隔壁的「📣 回報」「📄 你的履歷」同一個形狀。以前攤開放在最上面:
  // 手機上量到 336px,螢幕才 812px,等於每一頁先被它吃掉四成,他說「看了好躁」。
  // 正在跑的時候狀態直接寫在收起來的那一行,不必展開也知道跑到哪。
  // 找新職缺不是以卡為單位:能選的是「這一輪最多判幾張」(判越多越久)。指定特定職缺用卡片上的「找類似的」。
  // 找的那一段最多跑幾分鐘:跟「全部 N 張」同一個長相;空著 = 不限時(agent 自己決定找多久)。
  // 改了就存進設定(跨重整、跨裝置都一樣),同一格同時是「這輪」也是「以後」,設定頁不另外放。
  var FINDMIN=+CFG.find_minutes||0;
  function findNHTML(){
    return runNInput('research',0,'判幾張:全部','最多判幾張,空著是全部')+
      '<input class="runn" type="number" inputmode="numeric" min="1" max="999" data-findmin placeholder="不限時"'+
      ' title="找的那一段最多跑幾分鐘;空著是不限時(AI 自己決定)。時間到就停止找新的,找到的照樣判完進看板"'+
      ' aria-label="找幾分鐘,空著是不限時" value="'+(FINDMIN||'')+'"><span class="runn-u">分鐘</span>';
  }
  // 這輪條件(tools/find_terms.py):直接填數字,空著是不限。只在頁面欄位有引用核對後比較。
  var FINDTERMS=CFG.find_terms||{};
  var TERMS=[['posted_days','上架','天內','number',1],['applicants_max','應徵','人以下','number',0],
             ['salary_min','月薪','元以上','number',1],['exp_max','經驗要求','年以下','number',0],['location','地點','','text']];
  function findTermsHTML(){
    return '<div class="findterms" title="條件欄位引用核對後才比較；頁面缺欄位會留在待確認">'+
      TERMS.map(function(t){var v=FINDTERMS[t[0]]; v=(v===undefined||v===null)?'':v;
        return '<label class="fterm"><span class="fterm-k">'+t[1]+'</span>'+
          (t[3]==='text'
            ?'<input class="runn fterm-in" type="text" maxlength="80" data-fterm="'+t[0]+'" placeholder="不限,例如 台北 遠端" value="'+escA(String(v))+'">'
            :'<input class="runn fterm-in" type="number" inputmode="numeric" min="'+t[4]+'" data-fterm="'+t[0]+'" placeholder="不限" value="'+escA(String(v))+'">'+
             '<span class="runn-u">'+t[2]+'</span>')+
          (t[0]==='salary_min'?'<a class="fterm-src" href="https://www.exchangerate-api.com" target="_blank" rel="noopener"'+
            ' title="頁上寫年薪或外幣時,程式換成新台幣月薪:年薪除以 12,外幣照這裡每天更新的匯率">匯率:ExchangeRate-API</a>':'')+
          '</label>';}).join('')+'</div>';
  }
  // 讀面板上現在填的條件;有一格不合理回 null(並說哪一格)
  function readFindTerms(){
    var out={}, bad='';
    TERMS.forEach(function(t){
      var inp=document.querySelector('#findrow [data-fterm="'+t[0]+'"]'); if(!inp)return;
      var raw=String(inp.value).trim(); if(raw==='')return;
      if(t[3]==='text'){out[t[0]]=raw.slice(0,80);}
      else{var n=Number(raw); if(!Number.isInteger(n)||n<t[4]){bad=bad||(t[1]+'要寫 '+t[4]+' 以上的整數,空著是不限'); return;} out[t[0]]=n;}
    });
    if(bad){snack(bad); return null;}
    return out;
  }
  function findPanelHTML(){
    var run=!!FIND.running, dis=run?' disabled':'', n=seedList().length;
    var sum='找新職缺'+
      (run?'<span class="find-chip">'+ic('hourglass')+' '+esc(findWhat(FIND))+'・'+minsOf(FIND)+' 分鐘</span>'
          :(n?'<span class="n">指名 '+n+' 個待找</span>':''));
    return '<div id="findrow">'+fold('find',sum,
      '<div class="findbody">'+
        '<div class="findrow1">'+
          '<button class="stage-b adv" data-find="deep" type="button"'+(dis||(likedAny()?'':' disabled'))+
            ' title="'+(likedAny()?'照你按過喜歡、差一點的,挖同一間公司的其他缺、別家的同型缺':'還沒有按過喜歡或差一點的卡,更深沒有公司可以挖;先用「更廣」')+'">'+ic('play')+' 更深</button>'+
          '<button class="stage-b adv" data-find="wide" type="button"'+dis+
            ' title="找板上還沒出現過的職能,讓你有機會表態">'+ic('play')+' 更廣</button>'+
        '</div>'+
        (likedAny()?'':'<div class="find-st" data-firstfind>你還沒按過喜歡或差一點,「更廣」只能照履歷猜。知道想找什麼的話,先在下面寫一句再按「照這個方向找」比較準。</div>')+
        '<div class="findrow1 dir">'+
          '<textarea id="find-dir" class="find-in" rows="1" maxlength="300" placeholder="想往哪個方向挖？寫一句就好">'+esc(findDraft)+'</textarea>'+
          '<button class="stage-b adv" data-find="dir" type="button"'+dis+'>'+ic('play')+' 照這個方向找</button>'+
        '</div>'+
        '<div id="find-st" class="find-st">'+findStatusHTML()+'</div>'+
        '<div class="findrow1 dir">'+
          '<textarea id="add-urls" class="find-in" rows="1" placeholder="自己找到的職缺:貼網址(一次可以貼好幾個)"></textarea>'+
          '<button class="stage-b adv" data-addurls="1" type="button"'+((MISC.add||{}).running?' disabled':'')+'>'+
            ((MISC.add||{}).running?ic('hourglass')+' 加入中…':ic('plus')+' 加進新職缺')+'</button>'+
        '</div>'+
        addResultHTML()+
        seedRowsHTML()+
        findTermsHTML()+
        '<div class="findset">'+findNHTML()+agentFreeHTML()+pvBtn('find')+'</div>'+
        fold('findmore','找過幾輪 · 各找法的成績 · 丟掉的職缺',
          '<div id="find-score">'+findScoreHTML()+'</div><div id="find-rounds">'+findRoundsHTML()+'</div>'+turnedHTML(),
          {cls:'pb-morefold'})+
      '</div>',{id:'finddet',cls:'cuts-d find-d',hcls:'cuts-sum'})+'</div>';
  }
  // 每種找法的成效:找進板的職缺裡,你看過幾張、喜歡幾張(含加進準備區的)、不喜歡幾張。
  // 靠每張新缺記的出處(j.src)算;以前沒記,那一批歸在「更早進板」。
  // 最近幾輪:往哪找、判了幾張、送進板幾張、你後來怎麼表態、那輪 agent 自己寫的方向。
  // 指定方向的那幾輪可以直接說「別再往這找」(FB.__research__.mute),下一輪找缺的 agent 會看到。
  // 這輪條件擋掉幾張、各是哪一項(find.py 記的 terms_missed)
  function missedTerms(r){var m=r.terms_missed||{}, ks=Object.keys(m); if(!ks.length)return '';
    var n=0; ks.forEach(function(k){n+=m[k];});
    return '、不符條件 '+n+' 張('+ks.map(function(k){return k+' '+m[k];}).join('、')+')';}
  // 這輪丟掉的每一張(find.py 記的 gone,J-24):誰丟的(程式照你的設定、還是 agent 說的)、為什麼、程式讀到的那一頁截圖、
  // 核對過的刊登日人數月薪。他看截圖自己判斷有沒有讀錯丟錯;丟錯的直接按「加進看板」(貼網址那一條,一律成卡)。
  var GONE_RULE={'板上已經有':['prog','已在看板上'],'判過不送':['agent','以前判過不送'],'硬排除':['prog','你設的「一定不要」'],
    '封鎖公司':['prog','你封鎖的公司'],'不符條件':['prog','不符你設的條件'],'agent 說不投':['agent','agent 說不投'],'詐騙':['agent','agent 判成詐騙']};
  function goneSide(rule){return (GONE_RULE[rule]||['prog'])[0];}
  function goneFacts(g){var f=[];
    if(g.posted_at)f.push('刊登 '+g.posted_at);
    if(g.applicants!=null)f.push(typeof g.applicants==='number'?g.applicants+' 人應徵':'應徵人數'+g.applicants);
    if(g.salary_month!=null)f.push('月薪約 '+Math.round(Number(g.salary_month)).toLocaleString()+' 元(程式換算)');
    if(g.exp_years!=null)f.push('要 '+g.exp_years+' 年經驗');
    if(g.location)f.push('地點'+g.location+'(agent 說)');
    return f.join(' · ');}
  function goneRowHTML(g){var t=GONE_RULE[g.rule]||['prog',g.rule], facts=goneFacts(g),
    shot=g.shot?'/api/evidence?u='+encodeURIComponent(g.id)+'&amp;f='+encodeURIComponent(g.shot):'';
    return '<div class="gone">'+
      (shot?'<a class="gone-shot" href="'+shot+'" target="_blank" rel="noopener" title="程式讀到的那一頁(點開看整張)">'+
        '<img loading="lazy" alt="那一頁的截圖" src="'+shot+'"></a>':'<span class="gone-shot none">沒有截圖</span>')+
      '<div class="gone-b"><a class="gone-t" href="'+escA(g.id)+'" target="_blank" rel="noopener">'+esc(g.target||g.id)+'</a>'+
      '<div class="gone-why"><span class="gone-tag '+t[0]+'">'+(t[0]==='prog'?'程式':'agent')+'</span>'+esc(t[1])+
        (g.missed&&g.missed.length?':'+esc(g.missed.join('、')):'')+(g.why?'<q>'+esc(g.why)+'</q>':'')+'</div>'+
      (facts||g.when?'<div class="gone-f">'+esc([g.when?g.when+' 那一輪':'',facts].filter(Boolean).join(' · '))+'</div>':'')+
      // 板上已有的不用加;封鎖公司加了看板也收起來,要看先到設定解除封鎖
      (g.rule==='板上已經有'?'':g.rule==='封鎖公司'?'<div class="gone-f">要看這家先到設定解除封鎖</div>':
        '<button class="cust-b ask" type="button" data-goneadd="'+escA(g.id)+'"'+((MISC.add||{}).running?' disabled':'')+'>'+
        ic('plus')+' 丟錯了,加進看板</button>')+
      '</div></div>';}
  function goneHTML(r){var gs=r.gone||[]; if(!gs.length)return '';
    var prog=gs.filter(function(g){return goneSide(g.rule)==='prog';}).length;
    return fold('fgone:'+(r.round||''),'丟掉的 '+gs.length+' 張(照你的設定 '+prog+'、agent 說的 '+(gs.length-prog)+')',
      '<div class="gone-l">'+gs.map(goneRowHTML).join('')+'</div>',{cls:'find-rn gone-fold'});}
  // agent 判過不送的全部(.research/judged-no.jsonl):之後找到也不再讀,「最近幾輪」只留五輪,這裡一直看得到(J-24)。
  // 展開時才去讀;已經加回看板的不列。
  var TURNED=null;
  function turnedRows(){
    var on={}; jobs.forEach(function(j){on[j.id]=1;});
    var rs=(TURNED||[]).filter(function(r){return !on[r.url];});
    return rs.length?rs.map(function(r){return goneRowHTML({id:r.url,rule:r.rule||'agent 說不投',why:r.why,target:r.target,shot:r.shot,when:r.at});}).join('')
      :'<div class="gone-f">沒有</div>';}
  function loadTurned(){
    fetch('/api/turned-down').then(function(r){return r.json();}).then(function(d){TURNED=d.rows||[];
      var el=$('find-turned'); if(el)el.innerHTML=turnedRows();})
      .catch(function(){var el=$('find-turned'); if(el)el.textContent='讀不到判過不送的紀錄,重整再試一次';});}
  function turnedHTML(){
    return fold('findturned','agent 判過不送的職缺(之後找到也不再讀)',
      '<div id="find-turned" class="gone-l">'+(TURNED?turnedRows():'讀取中…')+'</div>',{cls:'find-rn gone-fold'});}
  document.addEventListener('toggle',function(e){var d=e.target;
    if(d&&d.tagName==='DETAILS'&&d.open&&d.getAttribute('data-fold')==='findturned')loadTurned();},true);
  function findRoundsHTML(){
    var rs=(D.research||[]).slice(-5).reverse(); if(!rs.length)return '';
    var mute=((FB['__research__']||{}).mute)||[];
    return '<div class="find-rounds"><div class="find-rh">最近幾輪</div>'+rs.map(function(r){
      var seen=0,like=0,dis=0;
      (r.added||[]).forEach(function(u){var f=FB[u]||{};
        if(f.s||f.app||f.rm)seen++; if(f.app||f.s==='like'||f.s==='grow')like++; else if(f.s==='dislike')dis++;});
      var what=(FIND_MODE[r.mode]||r.mode)+(r.direction?'「'+r.direction+'」':''), muted=!!r.direction&&mute.indexOf(r.direction)>=0;
      return '<div class="find-r"><div class="find-r1"><b>'+esc(what)+'</b><span class="find-rt">'+esc(r.round||'')+({finished:' · 跑完',timeup:' · 時間到收下的',failed:' · 沒跑完'}[r.end]||'')+'</span></div>'+
        '<div class="find-r2">判了 '+(r.judged||0)+' 張、送進板 '+(r.added||[]).length+' 張'+missedTerms(r)+';你看過 '+seen+'、喜歡 '+like+'、不喜歡 '+dis+
        (r.direction?'<button class="cust-b '+(muted?'take':'ask')+'" type="button" data-fmute="'+escA(r.direction)+'">'+
          (muted?ic('check')+' 說過別再找':'別再往這找')+'</button>':'')+'</div>'+
        roundLink('',r.rounds)+goneHTML(r)+
        (r.notes?fold('frn:'+(r.round||''),'那輪 agent 自己寫的','<div>'+esc(r.notes)+'</div>',{cls:'find-rn'}):'')+'</div>';
    }).join('')+'</div>';
  }
  function findScoreHTML(){
    var g={}, order=[];
    jobs.forEach(function(j){
      var s=j.src, k=s?(s.mode==='dir'?'dir:'+(s.direction||''):(s.mode||'?')):'old';
      if(!g[k]){g[k]={n:0,seen:0,like:0,dis:0};order.push(k);}
      var f=FB[j.id]||{}, t=g[k]; t.n++;
      if(f.s||f.app||f.rm)t.seen++;
      if(f.app||f.s==='like'||f.s==='grow')t.like++; else if(f.s==='dislike')t.dis++;});
    if(order.length===1&&order[0]==='old')return '';
    order.sort(function(a,b){return (a==='old')-(b==='old')||g[b].n-g[a].n;});
    function name(k){return k==='old'?'更早進板（沒記出處）':k.indexOf('dir:')===0?'方向「'+k.slice(4)+'」':(FIND_MODE[k]||k);}
    return '<table class="fn-t find-t"><thead><tr><th>找法</th><th>進板</th><th>你看過</th><th>喜歡</th><th>不喜歡</th></tr></thead><tbody>'+
      order.map(function(k){var t=g[k];
        return '<tr><td>'+esc(name(k))+'</td><td>'+t.n+'</td><td>'+t.seen+'</td><td>'+t.like+'</td><td>'+t.dis+'</td></tr>';}).join('')+
      '</tbody></table>';
  }
  function renderFind(){
    var fb=$('findbar'); if(!fb)return; fb.innerHTML=findPanelHTML();
    if(FOLD.findturned)loadTurned();   // 重畫後展開著的那一塊重新讀
  }
  // 進度一直在變,但他可能正在打方向:只換狀態字與按鈕,不重畫輸入框(游標與打到一半的字都留著)。
  function refreshFindUI(){
    var st=$('find-st'); if(!st){renderFind();return;}
    st.innerHTML=findStatusHTML();
    var row=$('findrow'); if(row)row.classList.toggle('run',!!FIND.running);
    document.querySelectorAll('#findrow [data-find]').forEach(function(b){b.disabled=!!FIND.running;});
  }
  // 伺服器帶回新的進度。準備區跑起來、跑完的那一下整頁重畫(卡片上的字要換),中間只換最上面那條。
  function takeRuns(v){
    ['prep','research','apply'].forEach(function(k){
      var p=v[k]; if(!p)return;
      var cur=(k==='prep')?PREP:(k==='apply'?APPLY:FIND);
      if(!p.running&&JSON.stringify(p)===JSON.stringify(cur))return;   // 沒在跑又沒變:不動
      var was=!!cur.running;
      if(k==='prep')PREP=p; else if(k==='apply')APPLY=p; else FIND=p;
      if(was&&!p.running)_runDone[k]=true;
      if(k==='prep'||k==='apply'){ if(was!==!!p.running)renderAll(); else if(k==='prep')refreshPrepUI(); else refreshApplyUI(); }
      if(k==='apply')renderFillList();
      else refreshFindUI();
    });
    var rp=v.replies;
    if(rp&&(rp.running||JSON.stringify(rp)!==JSON.stringify(REPLIES))){var rwas=!!REPLIES.running; REPLIES=rp;
      if(rwas&&!rp.running)_runDone.replies=true;
      if(rwas!==!!rp.running)renderAll(); else refreshRepliesUI();}
    // 貼網址加入、分類建議、客製:跑完講一聲;客製也要更新卡片上的檔案狀態。
    ['add','suggest','customize','sync'].forEach(function(k){var p=v[k]; if(!p)return; var cur=MISC[k]||{};
      if(!p.running&&JSON.stringify(p)===JSON.stringify(cur))return;
      var was=!!cur.running; MISC[k]=p; if(k==='add')renderFind();
      if(was&&!p.running){
        var ok=p.phase==='done';
        if(k==='add')snack(ok?(p.msg||'加好了'):('貼網址加入沒做完:'+(p.msg||'')),null,
          ok?{label:'去看',fn:function(){switchTab('none');}}:{label:'看紀錄',fn:function(){showLog('add');}});
        else if(k==='suggest') {snack(ok?'分類建議好了,在「設定 → 分類」':('分類建議沒做完:'+(p.msg||'')),null,
          ok?null:{label:'看紀錄',fn:function(){showLog('suggest');}}); if(active==='cfg')cfgLoad(renderCfg);}
        else if(k==='sync') {snack(p.msg||'全部同步完成'); if(active==='cfg'&&!CFGDIRTY)cfgLoad(renderCfg);}
        else _runDone.customize=true;
        srvGen=null;
      } else if(k==='customize'&&was!==!!p.running)renderAll();
      else if(active==='cfg'&&(k==='suggest'||k==='sync')&&CFGD&&!CFGDIRTY)renderCfg();
    });
    clearTimeout(_runTimer); _runTimer=null;
    if(PREP.running||FIND.running||APPLY.running||REPLIES.running||(MISC.add||{}).running||(MISC.suggest||{}).running||(MISC.customize||{}).running||(MISC.sync||{}).running)_runTimer=setTimeout(function(){_runTimer=null; syncFromServer();},4000);
  }
  // 按之前先把還沒送出的標記存完:cut_tailor 讀的是伺服器上的檔,他剛加進準備區、
  // 還在自動存計時裡的那幾張不先存,這一輪就會漏掉。
  function whenSaved(){
    flushSave(false);
    return new Promise(function(res){var n=0;(function w(){
      if(!saving&&unsavedCount()===0)return res(true);
      if(saveErr||n++>60)return res(false);
      setTimeout(w,100);})();});
  }
  var _resumePromptCancel=null;
  function askResumeText(message,onSubmit,onCancel,buttonLabel){
    var done=false, textId='resume-paste-text';
    function cancel(){if(done)return;done=true;_resumePromptCancel=null;onCancel&&onCancel();}
    _resumePromptCancel=cancel;
    modal('<div class="rzm-box rz-paste">'+
      '<button class="rzm-x" type="button">'+ic('x')+' 關閉</button><h2>貼上履歷內容</h2><p>'+esc(message)+'</p>'+
      '<textarea id="'+textId+'" class="cfg-in big" rows="14" style="width:100%;box-sizing:border-box" placeholder="貼上履歷文字"></textarea>'+
      '<div class="cfg-row end"><button class="cfg-b" id="resume-paste-cancel" type="button">取消</button>'+
      '<button class="cfg-b go" id="resume-paste-submit" type="button">'+esc(buttonLabel||'繼續')+'</button></div></div>','');
    var area=$(textId), submit=$('resume-paste-submit'), cancelBtn=$('resume-paste-cancel');
    if(cancelBtn)cancelBtn.addEventListener('click',closeModal);
    if(submit)submit.addEventListener('click',function(){
      var text=area?area.value.trim():'';
      if(!text){snack('請先貼上履歷內容');return;}
      done=true;_resumePromptCancel=null;closeModal();onSubmit(text);
    });
  }
  function startRun(kind,body,btn){
    function back(){ if(kind==='prep')refreshPrepUI(); else if(kind==='apply'||kind==='replies'||kind==='customize')renderAll(); else refreshFindUI(); }
    if(btn){btn.disabled=true; btn.textContent='送出中…';}
    whenSaved().then(function(ok){
      if(!ok){snack('有改動還沒存進去，先等存好再按'); back(); return;}
      return fetch('/api/run/'+kind,{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(body||{})})
        .then(function(r){
          if(r.status===403){snack('這個看板不收 agent 的操作'); back(); return;}
          return r.json().then(function(st){
            if(r.status===422&&st.paste_resume){askResumeText(st.msg,function(text){
              startRun(kind,Object.assign({},body||{},{resume_text:text}),btn);},back,
              kind==='suggest'?'繼續建議':'繼續找缺');return;}
            if(r.status!==200){snack(r.status===409&&st.running?(kind==='apply'?AGENT+' 還在跑上一輪,跑完再按卡上的「▶ 送出」':'正在跑,等它跑完'):st.msg||'沒送出去'); back(); return;}
            var v={}; v[kind]=st; takeRuns(v);
            if(kind==='research')renderFind();});});   // 按鈕字從「送出中…」換回來
    }).catch(function(){snack('沒送出去，再按一次'); back();});
  }
  // 伺服器送這一頁時就是這一版(D.sig);直接開檔沒有,就是 null(不知道,一定要拿)。
  // 以前一律從 null 開始,頁面一載入就把剛送來的職缺、標記、下一步再抓一次、再畫一次(#606)
  var srvGen=(D.sig||{}).gen||null, srvRev=(D.sig||{}).rev||null, syncing=false;
  function pullJobs(d){
    // 找缺那幾輪的紀錄(🔎 面板「最近幾輪」):空看板一輪全部丟掉時,職缺清單是空的、這份照樣要換
    var got=!!d.research; if(got)D.research=d.research;
    if(!d.jobs||!d.jobs.length)return got;
    jobs=d.jobs; LAZY={}; takeShip(d.ship_files);
    if(d.lang_behind){LANGBEHIND=d.lang_behind; renderCuts();}
    if(d.status)D.status=d.status;   // 投遞前驗收也會重跑;只換職缺不換它,卡上的 ⛔ 會停在舊的那一次
    return true;
  }
  // 別處改了標記:換成伺服器上的,他手上還沒存的那幾欄疊回去(只送改過的欄,所以兩邊都留得住)
  function pullFB(serverFB){
    var changed=false;
    Object.keys(serverFB).concat(Object.keys(FB)).forEach(function(k){
      if(!serverFB.hasOwnProperty(k)&&k.indexOf('__')===0)return;   // __notes__/__cuts__ 是本機預設,沒存過不能刪
      if(JSON.stringify(SAVED[k])===JSON.stringify(serverFB[k]))return;
      takeServer(k,serverFB[k],SAVED[k]); changed=true;});
    if(changed)$('data-fb').textContent=JSON.stringify(FB);
    return changed;
  }
  // waitForCurrent:呼叫的人要拿「現在」的狀態(存好設定之後交接);同步正在跑就等它跑完再讀一次,
  // 讀不到(存檔中、讀取失敗)就丟錯,不回 false 假裝讀過了
  var syncPromise=Promise.resolve(false), nextStale=false;   // nextStale:卡的下一步上一輪沒拿到,這一輪補拿
  // 要等的人最多等這麼久:手機上一個 /api/rev 掛住時,畫面不能一直停在「打開自動準備中…」
  var SYNC_WAIT_MS=15000;
  function syncFromServer(back,waitForCurrent){
    var p=syncRun(back,waitForCurrent);
    if(!waitForCurrent)return p;
    return new Promise(function(resolve,reject){
      var t=setTimeout(function(){reject(new Error('同步等太久,沒等到最新狀態'));},SYNC_WAIT_MS);
      p.then(function(x){clearTimeout(t); resolve(x);},function(e){clearTimeout(t); reject(e);});});
  }
  function syncRun(back,waitForCurrent){
    if(!canSave||saving){
      if(waitForCurrent)return Promise.reject(new Error(saving?'正在存檔,無法重新讀取最新狀態':'目前無法重新讀取最新狀態'));
      return Promise.resolve(false);
    }
    if(syncing)return waitForCurrent?syncPromise.catch(function(){}).then(function(){return syncRun(back,waitForCurrent);}):Promise.resolve(false);
    syncing=true; var ep=saveEpoch;
    // 輪詢先問一個小包(rev/gen),真的變了才去拿大的。以前每 20 秒抓一次 /api/jobs
    // 只為了讀 gen,那一包 1.26MB——他手機上一分鐘白流 3.8MB,還要解析同樣大小的 JSON。
    // null 的意思是「不知道伺服器上是哪一版,一定要拿」。以前寫成「null 就不比」,
    // 衝突之後設成 null 想逼它重拿,結果反而跳過:那張卡的伺服器版本永遠拿不回來,
    // 他之後每改一次都再被擋一次、改的東西再被丟一次,直到重整。
    // 哪一包拿到了才記哪一包的版本;沒拿到(或還沒輪到)的那包版本不動,下一輪只重拿它,不連拿到的一起重抓
    // back:剛打開或剛切回這個分頁(可能剛在別的程式改完母稿),先請伺服器比對原稿、變了就在背景先建材料。
    // 比對會動手建,所以是 POST;GET 一律只讀(別的網站一個連結就能讓你送出 GET)
    syncPromise=(back?fetch('/api/source-sync',{method:'POST'}).catch(function(){}):Promise.resolve())
      .then(function(){return fetch('/api/rev');}).then(function(r){return r.json();}).then(function(v){
      if(v&&v.server_version){
        if(SERVER_VERSION&&SERVER_VERSION!==v.server_version)SERVER_RELOAD_PENDING=true;
        SERVER_VERSION=v.server_version;
        if(SERVER_RELOAD_PENDING&&!hasUnsavedEdits()){
          syncing=false; location.reload(); return false;
        }
      }
      if(v&&v.err==='tampered'){takeTampered(v.msg); syncing=false;
        if(waitForCurrent)throw new Error(v.msg||'看板版本驗證失敗'); return false;}
      if(tampered){if(saveErr===tampered)saveErr=''; tampered=''; refreshBar();}   // 他處理好了
      var needJobs=(srvGen===null||v.gen!==srvGen), needFB=(srvRev===null||v.rev!==srvRev);
      takeRuns(v);   // 跑的時候每次都更新(「已 N 分鐘」要走);沒在跑就只在有變的時候
      if(!needJobs&&!needFB&&!nextStale){syncing=false; runDoneNote(); return false;}
      nextStale=true;
      var chain=Promise.resolve(false);
      if(needJobs)chain=chain.then(function(did){
        return fetch('/api/jobs').then(function(r){return r.json();}).then(function(d){
          var got=pullJobs(d)||did; srvGen=v.gen; return got;});});
      if(needFB)chain=chain.then(function(did){
        return fetch('/api/state').then(function(r){return r.json();}).then(function(fb){
          // 這包是輪詢開始時拿的;如果在等它的時候他剛好存了檔(或還在存),它就是存檔之前的舊版,
          // 照它去覆蓋剛存好的東西會讓他剛改的答案退回去。丟掉,srvRev=null 讓下一次輪詢重拿。
          if(saving||ep!==saveEpoch){srvRev=null;
            if(waitForCurrent)throw new Error('存檔中,無法重新讀取最新狀態'); return did;}
          // 別處改了標記(別的裝置按了版本、收下客製版…):要寄的檔案也整批重拿
          srvRev=v.rev;
          return pullFB(fb)?refreshShip().then(function(){return true;}):did;});});
      // 卡或驗收結果變了(背景改了卡、驗收跑完):每張卡的下一步也重拿,不用他重新整理(#341)
      chain=chain.then(function(did){
        return fetch('/api/next').then(function(r){return r.json();}).then(function(n){
          if(saving||ep!==saveEpoch||!n||typeof n!=='object'){   // 存檔途中拿的是存之前的,存檔回來會帶新的
            if(waitForCurrent)throw new Error('存檔中,無法重新讀取最新狀態'); return did;}
          var before=JSON.stringify(NEXT); NEXT=n; nextStale=false; return did||JSON.stringify(NEXT)!==before;});});
      return chain.then(function(did){syncing=false; if(did)renderAll(); runDoneNote(); return did;});
    }).catch(function(err){
      // 讀取失敗:沒拿到的那包版本沒動,下一輪自己會重拿。/api/rev 自己就失敗的(斷網、手機休眠)什麼都沒拿到,
      // 也什麼都不動,不然下一輪白抓一次 1.26MB 的 /api/jobs
      syncing=false;
      if(waitForCurrent)throw err; return false;});
    return syncPromise;
  }
  function hasUnsavedEdits(){
    var el=document.activeElement, editing=!!(el&&el.isConnected&&(/^(INPUT|TEXTAREA|SELECT)$/.test(el.tagName)||el.isContentEditable));
    return saving||unsavedCount()>0||!!(typeof CFGDIRTY!=='undefined'&&CFGDIRTY)||editing||typedNotSent();
  }
  // 要按按鈕才送的格子:打了字、還沒按就換版,字也要留著。
  // 彈出視窗有輸入格就整個算:多步的視窗重畫過,比不出哪一格改過
  var SEND_BY_BUTTON='[data-applynote],[data-cust-feedback],#find-dir,#add-urls,[data-wn-url],[data-wn-text],[data-wn-new-text],'+
    '#cfg-rnew,#cfg-anew,#cfg-skill-name,#cfg-skill-content,[data-cfresearch-name],[data-cfresearch-content]';
  function typedNotSent(){
    var ov=$('rzmodal');
    return !!(ov&&ov.style.display==='flex'&&ov.querySelector('input,textarea,select'))||
      [].some.call(document.querySelectorAll(SEND_BY_BUTTON),function(x){return x.value!==x.defaultValue;});
  }
  function maybeReloadForServerVersion(){
    if(SERVER_RELOAD_PENDING&&!hasUnsavedEdits())location.reload();
  }
  // 跑完的那一下:等卡片資料拉下來之後才講,「去看」點下去才看得到東西。
  function runDoneNote(){
    if(_runDone.prep){ _runDone.prep=false; var p=PREP||{};
      if(p.phase==='done')snack('履歷準備好了：'+preparedTo((p.ready!=null)?p.ready:(p.n||0)),null,{label:'去看',fn:function(){switchTab('ready');}});
      else if(p.phase==='failed'||p.phase==='died')snack('準備履歷沒跑完，詳情在「準備履歷」最上面');}
    if(_runDone.apply){ _runDone.apply=false; var a=APPLY||{}, rs=a.results||[], ok=rs.filter(function(x){return x.ok;}).length;
      if(a.phase==='done'){
        // 只算這一輪填好的(result 的 url 就是卡的 id);之前就在等你看的卡不算,不然「看頁面」會開到舊卡
        var done=rs.filter(function(x){return x.ok;}).map(function(x){return x.url;});
        var ready=a.stage==='submit'?[]:jobs.filter(function(j){return done.indexOf(j.id)>=0&&!!(nextOf(j.id).view||{}).review;});
        if(ready.length)snack(AGENT+' 填好了 '+ready.length+' 張,等你看過再確認送出',null,
          {label:'看頁面',fn:function(){openShot(ready[0].id);}});
        else snack(a.stage==='submit'?('送出 '+ok+'/'+rs.length+' 張成功'+(ok?',已搬到「已投出」':'')):
          (AGENT+' 填好 '+ok+'/'+rs.length+' 張,看過沒問題就按卡上的「確認送出」'),null,{label:'去看',fn:function(){switchTab(a.stage==='submit'&&ok?'sent':'ship');}});}
      else if(a.phase==='failed'||a.phase==='died')snack(AGENT+' 沒跑完,詳情在「可以投了」最上面');}
    if(_runDone.research){ _runDone.research=false; var f=FIND||{};
      if(f.phase==='done')snack((f.timeup?'找缺時間到：':'找缺完成：')+findTally(f)+findTook(f),null,{label:'去看',fn:function(){switchTab('none');}});
      else if(f.phase==='nothing')snack('這輪沒有找：'+(f.msg||''));
      else if(f.phase==='failed'||f.phase==='died')snack('找缺沒跑完，詳情在「找新職缺」');}
    if(_runDone.replies){ _runDone.replies=false; var q=REPLIES||{};
      if(q.phase==='done'||q.phase==='incomplete')snack((q.phase==='done'?'查應徵進度查完了:':'查應徵進度部分完成:')+(q.msg||'沒有新回音'),null,
        {label:'去看',fn:function(){switchTab('sent');}});
      else if(q.phase==='failed'||q.phase==='died')snack('查應徵進度沒跑完,詳情在「已投出」最上面');}
    if(_runDone.customize){ _runDone.customize=false; var c=MISC.customize||{};
      var ok=c.phase==='done'&&!c.msg&&c.done===c.n;
      snack(ok?'客製完成，等你檢查':('客製沒完成：'+(c.msg||'卡片上有原因')),null,
        {label:'去看',fn:function(){switchTab('ship');}});}
  }
  // 平常每 20 秒對一次;分頁切回前景時立刻對一次(手機擱著回來就是最新的)。
  setInterval(syncFromServer,20000);
  document.addEventListener('visibilitychange',function(){if(!document.hidden)syncFromServer(true);});
  window.addEventListener('focus',function(){syncFromServer(true);});
  // 換版等他打完字:離開輸入框就重新整理。彈出視窗裡的不算:按了按鈕、視窗剛關,那一下要送的還沒送出去,留給下一次輪詢
  document.addEventListener('focusout',function(e){if(e.target.closest&&e.target.closest('#rzmodal'))return; setTimeout(maybeReloadForServerVersion,0);});
  syncFromServer(true);   // 打開看板也是一個同步點(以前掛在 GET /)

  var buildGen=null, watching=false;
  function watchBuild(){
    if(watching)return; watching=true;
    var tries=0;
    $('savebar-lbl').textContent='背景整理要寄的檔案…';
    (function poll(){
      tries++;
      if(tries>120){watching=false;refreshBar();return;}   // 最多等 6 分鐘
      // 只問小包(gen、building 跟 /api/jobs 同名);以前每 3 秒抓整包職缺資料只為了讀這兩欄(#606)
      fetch('/api/rev').then(function(r){return r.json();}).then(function(d){
        if(buildGen===null)buildGen=d.gen;
        if(d.building||d.gen===buildGen){setTimeout(poll,3000);return;}
        buildGen=d.gen; watching=false;
        srvGen=null;                       // 逼下一次 sync 把新的卡片資料拉下來
        syncFromServer().then(function(){refreshBar('ok');});
      }).catch(function(){watching=false;refreshBar();});
    })();
  }

  $('tabs').addEventListener('click',function(e){
    var g=e.target.closest('[data-botgrp]');
    if(g){g=g.getAttribute('data-botgrp'); var k=LASTTAB[g];
      if(TAB_GRP[k]!==g)k=TABS.filter(function(t){return TAB_GRP[t[0]]===g;})[0][0];
      if(k!==active||REVIEW){switchTab(k); var next=document.querySelector('#tabs [data-botgrp="'+g+'"]'); if(next)next.focus();}
      else window.scrollTo(0,0); return;}
    var t=e.target.closest('.tab');
    if(t)switchTab(t.getAttribute('data-tab'));});
  // 手機橫捲的篩選列:哪一邊還有東西就亮那一邊的箭頭(CSS 的 .more-l/.more-r),點箭頭往那邊捲大半列。
  // 篩選列每次重畫都是新的元素,所以畫面有變動、視窗變寬窄都重算一次;捲動事件不冒泡,用 capture 接。
  function markEdges(el){var max=el.scrollWidth-el.clientWidth;
    el.classList.toggle('more-l',el.scrollLeft>2); el.classList.toggle('more-r',el.scrollLeft<max-2);}
  // 不等 requestAnimationFrame:分頁在背景(或剛切分頁)時 rAF 會被延後,新畫的篩選列那一刻沒有箭頭。
  // MutationObserver 本來就把同一輪的改動併成一次呼叫,畫面重畫前就標好
  function markAllEdges(){[].forEach.call(document.querySelectorAll('.ctlbar'),markEdges);}
  new MutationObserver(markAllEdges).observe(document.body,{childList:true,subtree:true});
  window.addEventListener('resize',markAllEdges);
  document.addEventListener('scroll',function(e){var t=e.target;
    if(t.matches&&t.matches('.ctlbar'))markEdges(t);},true);
  document.addEventListener('click',function(e){var t=e.target;
    if(!(t.matches&&t.matches('.more-l,.more-r'))||!window.matchMedia('(max-width:720px)').matches)return;   // 箭頭只畫在手機上
    var r=t.getBoundingClientRect(), dir=e.clientX>r.right-50?1:e.clientX<r.left+50?-1:0;
    if(dir&&t.classList.contains(dir>0?'more-r':'more-l'))t.scrollBy({left:dir*t.clientWidth*.7,behavior:'smooth'});});
  markAllEdges();
  // 自己畫的下拉:永遠貼著按鈕下緣開,點外面或 Esc 關掉。
  var CTL_ITEMS={}, _menuFor=null;
  function closeMenu(){var m=$('ctlmenu'); if(m)m.remove(); _menuFor=null;}
  function openMenu(btn){
    var name=btn.getAttribute('data-ctl'), items=CTL_ITEMS[name]||[];
    var f=filterOf(name), cur=f?FV[name]:{cat:activeCat,tag:activeFacet,sort:sortBy,sent:sentSec,saved:(savedNow()||{}).id}[name];
    closeMenu();
    var m=document.createElement('div'); m.id='ctlmenu'; m.className='ctlmenu';
    m.innerHTML=items.map(function(o){
      var many=f&&!f.opts, on=many?(o[0]==='0'?!cur.length:cur.indexOf(o[0])>=0):String(o[0])===String(cur);
      var b='<button type="button" class="ctlopt'+(on?' on':'')+'" data-val="'+escA(String(o[0]))+'"'+(many?' aria-pressed="'+on+'"':'')+'>'+
        '<span>'+(many&&o[0]!=='0'?'<i class="ctlchk">'+(on?ic('check'):'')+'</i>':'')+esc(o[1])+'</span>'+(o[2]===undefined||o[2]===''?'':'<b>'+o[2]+'</b>')+'</button>';
      return name==='saved'?'<div class="ctlrow">'+b+'<button type="button" class="ctl-act" data-fdel="'+escA(o[0])+'" aria-label="刪掉常用條件「'+escA(o[1])+'」">'+ic('x')+'</button></div>':b;}).join('')+
      (f&&f.opts?(cur>0&&f.opts.some(function(o){return o[0]===-2;})?'<button type="button" class="ctlopt" data-funk="'+name+'" aria-pressed="'+!!FU[name]+'"><span><i class="ctlchk">'+(FU[name]?ic('check'):'')+'</i>查不到的也留著</span></button>':'')+
        '<form class="ctlown" data-fown="'+name+'"><input type="number" inputmode="numeric" min="1" max="99999999" step="1" required placeholder="自己填" aria-label="'+f.l+'自己填幾'+f.unit+'"'+
        (cur>0?' value="'+cur+'"':'')+'><span>'+f.unit+'</span><button type="submit" class="ctl-act">套用</button></form>':'');
    document.body.appendChild(m);
    var r=btn.getBoundingClientRect();
    m.style.left=Math.max(8,Math.min(r.left,window.innerWidth-m.offsetWidth-8))+'px';
    m.style.top=(r.bottom+6)+'px';                    // 一律往下開
    var over=(r.bottom+6+m.offsetHeight)-(window.innerHeight-8);
    if(over>0)m.style.maxHeight=Math.max(160,m.offsetHeight-over)+'px';   // 空間不夠就自己捲,不翻上去
    _menuFor=name;
  }
  document.addEventListener('click',function(e){
    if(e.target.closest('#ctlmenu')||e.target.closest('[data-ctl]'))return;
    closeMenu();
  });
  document.addEventListener('keydown',function(e){ if(e.key==='Escape')closeMenu(); });
  // 手機在選單裡打字會跳出鍵盤、畫面變矮,那一次不收選單
  window.addEventListener('resize',function(){var a=document.activeElement; if(!(a&&a.closest&&a.closest('#ctlmenu form')))closeMenu();});
  document.addEventListener('click',function(e){
    var opt=e.target.closest('#ctlmenu .ctlopt'); if(!opt)return;
    var k=opt.getAttribute('data-funk')||_menuFor, v=opt.getAttribute('data-val'), f=filterOf(k);
    if(v===null){FU[k]=!FU[k]; applyCtl(k,FV[k]);} else applyCtl(k,v);
    if(!f||f.opts){closeMenu(); return;}
    // 分類可以連續勾好幾個:選單留著
    var b=document.querySelector('#app [data-ctl="'+k+'"]'); if(!b){closeMenu(); return;}
    var y=$('ctlmenu').scrollTop; openMenu(b); $('ctlmenu').scrollTop=y;
    var o=[].filter.call($('ctlmenu').querySelectorAll('.ctlopt'),function(x){return x.getAttribute('data-val')===v;})[0]; if(o)o.focus({preventScroll:true});
  });
  document.addEventListener('submit',function(e){var own=e.target.closest('[data-fown]'); if(!own)return; e.preventDefault();
    applyCtl(own.getAttribute('data-fown'),own.querySelector('input').value); closeMenu();});
  document.addEventListener('click',function(e){
    var del=e.target.closest('[data-fdel]'), t=e.target.closest('[data-moref],[data-fsave]');
    if(del){closeMenu(); FB['__filters__']=(FB['__filters__']||[]).filter(function(x){return x.id!==del.getAttribute('data-fdel');});
      edit(['__filters__'],'刪掉這組常用條件了'); return;}
    if(!t)return;
    if(t.hasAttribute('data-fsave')){saveCond(); return;}
    MOREF=!MOREF; renderApp(); var b=document.querySelector('#app [data-moref]'); if(b)b.focus({preventScroll:true});});
  function applyCtl(k,v){
    if(k==='sent'){sentSec=v; renderApp(); return;}
    userFiltered=true;
    var f=filterOf(k);
    if(f&&f.opts)FV[k]=readFilter(f,v);
    else if(f)FV[k]=v==='0'?[]:FV[k].indexOf(v)>=0?FV[k].filter(function(x){return x!==v;}):FV[k].concat([v]);
    else if(k==='cat')activeCat=v;
    else if(k==='tag'){activeFacet=v; if($('facetf'))renderFacetInd();}
    else if(k==='sort')sortBy=v;
    else if(k==='saved'){useSaved((FB['__filters__']||[]).filter(function(x){return x.id===v;})[0]||{}); if($('facetf'))renderFacetInd();}
    saveFilters();
    renderApp(); saveView();
  }
  // 卡上換履歷版本(resume_id)/換語言(lang):同一套
  function switchFile(id,field,val,label){
    var what=field==='lang'?'語言':'履歷';
    // 按的是原本就亮著的那顆(沒自己選過時亮的是 agent 判的):什麼都沒變。比實際生效的選擇,
    // 以前語言只比他自己選過的,點了亮著的那顆也會取消確認送出、叫 agent 整張重填
    if((pickOf(jobOf(id)||{id:id})||{})[field==='lang'?'lang':'variant']===val)return;
    if(dsBusyWhy(id)){snack(dsBusyWhy(id)); return;}
    var set={}; set[field]=val;
    // 後台自己看要寄的檔案真的變了沒,變了已填好的頁標「上傳的是舊檔」(#341);存好的卡回來才畫。
    // 誤觸要能當場反悔:復原單送回去,這張沒被別處動過就整張放回;已經開始重填了,換回來的那一欄照樣算換檔(修正 12)
    press(id,null,set,what+'切成「'+label+'」',{then:function(){askShip(id);}});
  }
  // 清掉條件(篩選表上的、類別、標籤)。搜尋層上的那顆留著搜尋的字(keepQ),其他地方連搜尋字一起清
  function qClear(){searchQuery=''; syncQ(); applyFilterUI();}
  function clearAllConds(keepQ){FILTERS.forEach(function(f){FV[f.k]=readFilter(f,'');}); FU={}; activeCat='all';activeFacet='';userFiltered=false;
    if(!keepQ){searchQuery=''; if($('q'))$('q').value='';}
    saveFilters(); renderApp(); saveView();}
  function appClick(e){
    if(e.target.closest('[data-rvstart]')){rvStart(); return;}
    var atk=e.target.closest('[data-autotake]');
    if(atk){var stg=atk.getAttribute('data-autotake'), A=FB['__auto__']; if(!A)return;
      var n0=(A.skip||[]).length, take=autoOld(stg);
      A.skip=(A.skip||[]).filter(function(i){return take.indexOf(i)<0;});
      edit(['__auto__'],'交給自動了:'+(n0-A.skip.length)+' 張');
      return;}
    if(e.target.closest('[data-autoprep]')){autoPrepOn(); return;}
    if(e.target.closest('[data-todorm]')){bulkRemove(bulkPick('todorm',todoRmList().map(function(j){return j.id;})),'不投了的缺'); return;}
    var rmb=e.target.closest('[data-rmback]'); if(rmb){rmBack(rmb.getAttribute('data-rmback')); return;}
    if(e.target.closest('[data-riskrm]')){riskRemove(); return;}
    if(e.target.closest('[data-mehrm]')){bulkRemove(bulkPick('meh',mehOld(LASTLIST).filter(function(j){return !justMarked[j.id];}).map(function(j){return j.id;})),'放太久的「普通」'); return;}
    if(e.target.closest('[data-rvexit]')){rvExit(); return;}
    if(e.target.closest('[data-rvlast]')){rvBackToLast(); return;}
    var rva=e.target.closest('[data-rvat]'); if(rva){rvAt(+rva.getAttribute('data-rvat')); return;}
    var rvg=e.target.closest('[data-rvgo]'); if(rvg){if(!rvg.disabled)rvGo(+rvg.getAttribute('data-rvgo')); return;}
    var vdb=e.target.closest('.vd-b[data-vd]');   // 版本那組;語言鈕(.lg)另外處理
    if(vdb){switchFile(vdb.getAttribute('data-vd'),'resume_id',vdb.getAttribute('data-vv'),vdb.textContent.trim()); return;}
    // 語言由使用者最終決定,存進他的標記裡(agent 的判斷只是預設值)
    var lgb=e.target.closest('.vd-b.lg');
    if(lgb){switchFile(lgb.getAttribute('data-lg'),'lang',lgb.getAttribute('data-lv'),lgb.textContent.trim()); return;}
    var _cl=e.target.closest('.srv.clamp,.fact-t');
    if(_cl){_cl.classList.toggle('open'); return;}
    // ---- 🎤 面試準備 ----
    var ivpk=e.target.closest('[data-ivpk]');
    if(ivpk){var ivrow=ivpk.closest('[data-iv]'), ivid=ivrow.getAttribute('data-iv'), ivjb=ivrow.getAttribute('data-ivjb')||'', ivit=ivjb?ivEff(ivjb,ivid):ivItem(ivid); if(!ivit)return;
      IVPICK[ivid]=parseInt(ivpk.getAttribute('data-ivpk'),10);
      // 只換這一題裡面,不重畫整頁:他的手指還停在這一題上
      ivrow.querySelector('.iv-pick').outerHTML=ivPickHTML(ivit);
      ivrow.querySelector('.iv-say').innerHTML=ivBodyHTML(ivit);
      var ivd=ivrow.querySelector('[data-ivdur]'); if(ivd)ivd.outerHTML=ivDurHTML(ivit,'iv-dur');
      return;}
    var ivr=e.target.closest('[data-ivread]'); if(ivr){var rrow=ivr.closest('[data-iv]'); openRead(rrow.getAttribute('data-iv'),rrow.getAttribute('data-ivjb')||''); return;}
    if(e.target.closest('[data-ivclr]')){ivQuery=''; syncQ(); applyFilterUI(); renderApp(); return;}
    var ivg=e.target.closest('[data-ivgo]');
    // 跳到這一家那一塊,不是丟到頁首自己找
    if(ivg){ivSetView('iv',ivg.getAttribute('data-ivgo')); switchTab('iv'); return;}
    var _spv=e.target.closest('[data-srcpv]');   // 按著 ⌘/Ctrl 點附件還是照瀏覽器的另開分頁
    if(_spv&&!e.metaKey&&!e.ctrlKey){e.preventDefault(); previewPage(_spv.getAttribute('data-srcpv')); return;}
    var _ro=e.target.closest('.rz-open'); if(_ro){openResume(_ro.getAttribute('data-rz'),_ro.getAttribute('data-var')); return;}
    // 找缺那一塊在 #app 外面,整頁重畫畫不到它:直接打開(toggle 會記進 FOLD)
    if(e.target.closest('[data-openfind]')){var fr=$('findrow'), fd=fr&&fr.querySelector('details[data-fold="find"]');
      if(fd){fd.open=true; fr.scrollIntoView({block:'start'});} return;}
    if(e.target.closest('[data-qclr]')){qClear(); renderApp(); saveView(); return;}
    if(e.target.closest('[data-clearall]')){clearAllConds(false); return;}
    var ctl=e.target.closest('[data-ctl]');
    if(ctl){ if(_menuFor===ctl.getAttribute('data-ctl'))closeMenu(); else openMenu(ctl); return;}
    var _fg=e.target.closest('[data-f]'); if(_fg){var fv=_fg.getAttribute('data-f'); activeFacet=(activeFacet===fv?'':fv); userFiltered=true; if($('facetf'))renderFacetInd(); renderApp(); saveView(); return;}
    var _ra=e.target.closest('[data-readyall]');
    if(_ra&&!_ra.disabled){readyAllToShip(); return;}
    var _lp=e.target.closest('[data-likeprep]');
    if(_lp){if(!_lp.disabled)likeAllToPrep(); return;}
    var _so=e.target.closest('[data-sentopen]');
    if(_so){var sn=_so.closest('article')&&_so.closest('article').querySelector('details.sentnow');
      if(sn){sn.hidden=false; sn.open=true; sn.scrollIntoView({block:'nearest'});} else snack('這張還沒有可以記的履歷'); return;}
    var _sd=e.target.closest('[data-seed]');
    if(_sd){var sid=_sd.getAttribute('data-seed'), sj=jobOf(sid)||{id:sid};
      seedAdd('job',sid,(sj.target||sid)); return;}
    var _cs=e.target.closest('[data-coseed]');
    if(_cs){e.preventDefault(); var sco=_cs.getAttribute('data-coseed'); seedAdd('co',sco,sco); return;}
    var _cp=e.target.closest('[data-coprep]');
    if(_cp){e.preventDefault(); coPrepAll(_cp.getAttribute('data-coprep')); return;}
    var _cr=e.target.closest('[data-corm]');
    if(_cr){e.preventDefault(); coRmAll(_cr.getAttribute('data-corm')); return;}   // 在公司列(summary)上:不擋會順便開合
    var _ck=e.target.closest('[data-coback]');
    if(_ck){e.preventDefault(); coBackAll(_ck.getAttribute('data-coback')); return;}
    var _bb=e.target.closest('[data-block]');
    if(_bb){e.preventDefault(); toggleBlock(_bb.getAttribute('data-block')); return;}   // 同上
    // 公司列要打開:點下去就先把卡畫好(開合本身交給 <details>)
    var _co=e.target.closest('summary.cohead');
    if(_co&&!_co.parentNode.open)fillCo(_co.parentNode);
    // 代投:讓 agent 填表單 / 核准送出 / 取消核准 / 送出。最後一關一定是他按「✅ 核准送出」:
    // 確認存下當下每一題的答案快照,之後答案一改確認就作廢(伺服器也會檢查)。
    var arun=e.target.closest('[data-applyrun]');
    if(arun){var ast=arun.getAttribute('data-applyrun'); startRun('apply',{stage:ast,limit:ast==='fill'?runN('apply'):0},arun); return;}
    var afo=e.target.closest('[data-applyfixopen]');
    if(afo){var fo=afo.getAttribute('data-applyfixopen'); APFIX[fo]=!APFIX[fo]; renderAll(fo);
      if(APFIX[fo]){var fin=document.querySelector('[data-applynote="'+CSS.escape(fo)+'"]'); if(fin)fin.focus();} return;}
    var afx=e.target.closest('[data-applyfix]');
    if(afx){var fu=afx.getAttribute('data-applyfix'), fin2=afx.parentNode.querySelector('[data-applynote]'),
        fnote=((fin2&&fin2.value)||'').trim(), frf=((formOf({id:fu})||{}).f||[]).some(function(x){return x.refill;});
      if(!fnote&&!frf){snack('寫一下要 '+AGENT+' 改什麼'); if(fin2)fin2.focus(); return;}
      APFIX[fu]=false; startRun('apply',{stage:'fix',url:fu,note:fnote},afx); return;}
    var apv=e.target.closest('[data-approve]');
    if(apv){var au=apv.getAttribute('data-approve'), aj=jobOf(au), ablk=confirmWhy(au);
      if(ablk){snack('這張還不能確認送出:'+ablk); return;}
      // 確認時記下的答案由後台當下算(#340 user story 9),這裡只送按下去的時間;後台照同一份檢查清單再擋一次
      // 確認後 8 秒內按「復原」就不送(Gmail 的「復原傳送」):送出排在後台(分頁關掉照樣送),時間到確認還在才叫 agent 去送。
      // 這段時間卡上寫幾秒後開始送出、不給「▶ 送出」(下一步的 due);時間到再跟後台拿一次,畫成正在送
      // seen = 畫面上這一輪填表的時間:別處已經重填過的話後台不收,他沒看過的內容不會送出
      press(au,{ev:'confirm',data:{seen:((FB[au]||{}).apply||{}).at||null}},null,'已確認「'+(aj?cardName(aj):'')+'」,8 秒後 '+AGENT+' 開始送出',
        {then:function(){setTimeout(function(){srvRev=null; syncFromServer();},(nextOf(au).view||{}).due*1000+500||8500);}});
      return;}
    var aun=e.target.closest('[data-unapprove]');
    if(aun){var uu=aun.getAttribute('data-unapprove');
      press(uu,{ev:'unconfirm'},null,'已取消確認'); return;}
    var acl=e.target.closest('[data-applyclear]');
    // 確認沒送出:不直接回你已確認(修正 3):頁還在 → 重新看過、再按確認送出;頁不在 → 重填;換過檔 → 上傳的是舊檔。
    // 這張跟送出有關的回報(送出沒確認成功、去信箱查)後台一起收掉(#316)
    if(acl){var cu=acl.getAttribute('data-applyclear');
      press(cu,{ev:'not_sent',data:{at:new Date().toISOString()}},null,'好,這張重新看過再確認送出'); return;}
    // 送出結果不明、他查到其實送出了:跟 agent 送出走同一個「已送出」移動,證據就是 agent 當時存的那份(沒看到成功頁的紀錄)。
    var acs=e.target.closest('[data-actsent]');
    if(acs){var su=acs.getAttribute('data-actsent');
      delete justMarked[su];
      // 證據就是 agent 當時那一份;這張之前還開著的回報(送出沒確認成功)後台一起收掉,復原一起放回
      press(su,{ev:'actually_sent',data:{by:'agent',at:new Date().toISOString(),sent_at:today()}},null,
        '好,這張移到「已投出」,'+AGENT+' 當時的紀錄留著',{next:{label:'去看「已投出」',fn:function(){goToJob(su,'sent');}}});
      return;}
    var rc=e.target.closest('[data-runctl]');
    if(rc){var ra=rc.getAttribute('data-runctl').split(':');
      if(ra[1]==='stop'&&!confirm(rc.hasAttribute('data-graceful')?'停掉這一輪?已經判完的會進看板;找到還沒判的存起來,下一輪先判。':
        rc.hasAttribute('data-force')?'強制停掉?還在收的就不收了。':'停掉這一輪?做到一半的會留著,下次再按一次。'))return;
      rc.disabled=true;
      fetch('/api/run/'+ra[0]+'/'+ra[1],{method:'POST'}).then(function(r){return r.json();}).then(function(st){
        var v={}; v[ra[0]]=st; takeRuns(v); renderAll(); if(ra[0]==='research')renderFind();
        snack(st.ok?(ra[1]==='stop'&&st.finishing?'收工中:做完的會收下':{pause:'暫停了,'+AGENT+' 停在原地',resume:'繼續跑了',stop:'停掉了'}[ra[1]]):(st.msg||'沒做成'));
      }).catch(function(){snack('沒送出去,再按一次'); rc.disabled=false;});
      return;}
    var rrun=e.target.closest('[data-replyrun]');
    if(rrun){startRun('replies',{limit:runN('replies')},rrun); return;}
    var one=e.target.closest('[data-runone]');
    if(one){var ok_=one.getAttribute('data-runone').split('|'), ou=ok_[1];
      if(ok_[0]==='apply')startRun('apply',{stage:'fill',url:ou},null); else startRun(ok_[0],{url:ou},null);
      snack({prep:'只準備這一張,'+(FLOW.auto_advance?'好了驗收過就自動進「可以投了」':'跑完會自己送去「待你決定」'),apply:AGENT+' 只填這一張',replies:'只查這一張的應徵進度'}[ok_[0]]); return;}
    var tgo=e.target.closest('[data-todogo]');
    if(tgo){goToJob(tgo.getAttribute('data-todogo'),active); return;}
    if(e.target.closest('[data-heldgo]')){var hd=document.querySelector('#app details[data-fold="st:ready"]'); if(!hd)return;
      hd.open=true; hd.scrollIntoView({block:'start'}); hd.querySelector('summary').focus({preventScroll:true}); return;}
    // agent 照回音自動改的狀態:復原(回到改之前,之後不會再因為同一則回音改回來)或確認(收起提示)
    var oun=e.target.closest('[data-ocundo]');
    if(oun){var ou=oun.getAttribute('data-ocundo'), om=FB[ou]||{}, oa=om.oc_auto; if(!oa)return;
      // 那一則回音標成「他說不對」,之後不會再因為它改回來;結果走「記結果」事件(後台算日期)。
      // 程式改之前的日期存在 from_at(progress.py):原封放回。只照 from 重算的話,
      // 沒下文 → 面試 → 復原會留著面試日期、沒下文日期變成今天,成效表把它算成有回音、面試過
      var rp=clone(om.replies), ri=((rp||{}).items||[]).find(function(x){return x&&x.id===oa.by;}), set={};
      if(ri){ri.effect_rejected=true; set.replies=rp;}
      if(oa.s==='ghost')set.ghost_no=1;
      press(ou,{ev:'outcome',data:{s:oa.from||'',oc_at:oa.from_at||null}},set,'改回「'+ocLabel(oa.from||'')+'」');
      return;}
    var swu=e.target.closest('[data-swundo]');
    if(swu){press(swu.getAttribute('data-swundo'),{ev:'sent_with_wrong'},null,'拿掉了,這次投遞不再自動記哪一份'); return;}
    var rmb=e.target.closest('[data-rpmaybe]');
    if(rmb){var mu=rmb.getAttribute('data-rpmaybe'), mt=rpMaybe(FB[mu]||{}); if(!mt.length)return;
      mt.forEach(function(x){x.maybe_ok=1;}); edit([mu],'收掉了'); return;}
    var rdn=e.target.closest('[data-rpdone]');
    if(rdn){var ru=rdn.getAttribute('data-rpdone'), rt=rpTodos(FB[ru]||{}); if(!rt.length)return;
      rt.forEach(function(x){x.done=1;}); edit([ru],'收掉了'); return;}
    var asb=e.target.closest('[data-applysubmit]');
    if(asb){startRun('apply',{stage:'submit',url:asb.getAttribute('data-applysubmit')},asb); return;}
    // 答案庫:確認、從卡片跳過來、新增、刪(可復原)。開合交給 <details>,這裡不管。
    // 答案庫每一顆按鈕按了都能復原(他怕手滑):存好時後台回復原單,復原就把它送回去。
    var aok=e.target.closest('[data-ansok]');
    if(aok){e.preventDefault();   // ✓ 在那一列(summary)上:不擋的話按 ✓ 會順便把那一列打開
      var aoe=ansOf(aok.getAttribute('data-ansok')); if(!aoe)return;
      ansConfirm(aoe); edit(['__ans__'],'已確認「'+(aoe.q||aoe.k)+'」'); return;}
    var apj=e.target.closest('[data-anspj]');
    if(apj){e.preventDefault(); ansTogglePj(apj.getAttribute('data-anspj')); return;}
    var ago=e.target.closest('[data-ansgo]');
    if(ago){var gk=ago.getAttribute('data-ansgo'), ge=ansOf(gk);
      FOLD['ans']=1; FOLD['ans:'+gk]=1; if(ge&&!ansNeed(ge))FOLD['ans:done']=1; ansQuery=''; renderAll();
      var grow=document.querySelector('#app .ansrow[data-k="'+CSS.escape(gk)+'"]');
      if(grow){var field=grow.querySelector('.ans-t:not([readonly]):not(:disabled)');
        (field||grow).scrollIntoView({block:'center'}); if(field)field.focus({preventScroll:true}); grow.classList.add('justhere');
        setTimeout(function(){grow.classList.remove('justhere');},2400);}
      return;}
    var aadd=e.target.closest('[data-ansadd]');
    if(aadd){var nk='u'+Date.now().toString(36);
      FB['__ans__'].push({k:nk,q:'',v:'',why:'',at:today()});
      FOLD['ans']=1; FOLD['ans:done']=1; FOLD['ans:'+nk]=1;
      dirty['__ans__']=true; renderAll(); refreshBar(); scheduleSave(2000);
      var nq=document.querySelector('#app .ansrow[data-k="'+CSS.escape(nk)+'"] .ans-q'); if(nq)nq.focus(); return;}
    var ansd=e.target.closest('[data-ansd]');
    if(ansd){var dk=ansd.getAttribute('data-ansd'), di=ansIndex(dk), de=ansList()[di]; if(!de)return;
      var dl=de.q||de.k;
      // 清掉還是刪掉、哪幾張表單要重打、哪幾張確認作廢,後台照整份看板算(form_record.redo;不在看板上的卡也算)。
      // 這裡只送 {redo: 鍵}(剛新增還沒存的,跟著同一包先存再清),後台回話才講是清掉還是刪掉;復原送回它的復原單
      ansd.disabled=true;
      REDO_DONE[dk]=function(slips){
        snack(ansOf(dk)?'已清掉「'+dl+'」的答案,下一輪 '+AGENT+' 會代填':'已刪掉「'+dl+'」',function(){undo(slips);});};
      EVENTS.push({redo:dk}); refreshBar(); scheduleSave(300);
      return;}
    // 移動階段會讓這張卡離開目前分頁,所以要重畫;但不要捲回最上面——
    // 一路標下來會被丟回頂端,446 張要重找位置。留在原地。
    var adv=e.target.closest('[data-adv]');
    if(adv){var aid=adv.closest('article').getAttribute('data-fid'), av=adv.getAttribute('data-adv');
      FB[aid]=FB[aid]||{};
      if(av==='sent'&&dsBusyWhy(aid)){snack(dsBusyWhy(aid)); return;}
      delete justMarked[aid];   // 進了管線就該離開這一頁;留在原地只對「剛標完心情」有意義
      var LBL={prep:'準備履歷',ready:READY_NAME,ship:'可以投了',sent:'已投出'}, nxt={label:'去看'+LBL[av],fn:function(){goToJob(aid,av);}};
      if(av==='sent'){
        // 跟 agent 送出、平台對帳走同一個「已送出」移動(表單鎖住、待重打清掉、那一頁的紀錄收進歷史),只差證據來源。
        // 寄出去的是哪一份(sent_v)由伺服器存檔時記(ship.record_sent),看板不自己寫。
        // 他自己在外部送出了:這張之前還開著的回報(填表沒成、送出沒確認成功…)都過時了,卡上也不再畫原因
        // 那些回報後台一起收掉,復原一起放回
        press(aid,{ev:'sent_manual',data:{by:'manual',at:new Date().toISOString(),sent_at:today()}},null,'已移到「'+LBL[av]+'」',
          {then:function(){rvDone(aid,250);},next:nxt});
        return;}
      press(aid,null,{app:av},'已移到「'+LBL[av]+'」',{then:function(){rvDone(aid,250);},next:nxt});
      return;}
    var ag=e.target.closest('[data-again]');
    if(ag){var gid=ag.closest('article').getAttribute('data-fid');
      delete justMarked[gid];
      press(gid,{ev:'retry'},null,'上一次的紀錄留著,這張回到「可以投了」,會用現在的履歷重填',{next:{label:'去看「可以投了」',fn:function(){goToJob(gid,'ship');}}});
      return;}
    // 沒送成:agent 親手送出、看到過已收到申請頁的卡,他查過其實沒送成。先跳確認(手滑按下去就會對同一家再投一次);
    // 送出證據連同這一輪的填表紀錄收進投遞歷史(標明是他說 agent 看錯),卡回到可以投了、還沒填,自動流程開著就重填
    var us=e.target.closest('[data-undosent]');
    if(us){var nid=us.closest('article').getAttribute('data-fid');
      if(!confirm(AGENT+' 當時看到了已收到申請的頁面,確定沒送成?'))return;
      delete justMarked[nid];
      press(nid,{ev:'undo_sent',data:{at:new Date().toISOString()}},null,'好,送出紀錄收進投遞歷史,這張回到「可以投了」重填',
        {next:{label:'去看「可以投了」',fn:function(){goToJob(nid,'ship');}}});
      return;}
    var bk=e.target.closest('[data-back]');
    if(bk){var bid=bk.closest('article').getAttribute('data-fid');
      FB[bid]=FB[bid]||{};
      var _to=bk.getAttribute('data-back'), _bw=dsBusyWhy(bid), _app=FB[bid].app, _BL={prep:'準備履歷',ready:READY_NAME,ship:'可以投了'};
      if(_bw){snack(_bw); return;}
      delete justMarked[bid];
      var _bmsg=_to?'已退回「'+(_BL[_to]||_to)+'」':'已退出流程,回到「'+tabLabel(sentOf(bid)||'none')+'」';
      // 從已投出退回 = 當作這一步沒發生過(手動搬錯、平台對帳配錯):投遞日、寄出的版本、回音都收掉,表單解凍。
      // 只給你在外部送出、平台對帳進來的卡;agent 親手送出的給「沒送成」(狀態表不准退回)
      if(_app==='sent')press(bid,{ev:'back',data:{at:new Date().toISOString(),to:_to||'ship'}},null,_bmsg);
      // 退出可以投了:你之前的「確認送出」一起作廢。以前留著,再推回來卡上立刻是「▶ 送出」,一按就送
      else press(bid,_app==='ship'?{ev:'leave'}:null,{app:_to||null},_bmsg);
      return;}
    // 已投遞的結果:只換那張卡上的字跟上面那排數字,卡片不搬家(規矩跟標心情一樣)。
    var pg=e.target.closest('[data-prep]');
    if(pg){if(!pg.disabled)startRun('prep',{limit:runN('prep')},pg); return;}
    var ocb=e.target.closest('[data-oc]');
    if(ocb){var oid2=ocb.closest('[data-fid]').getAttribute('data-fid'), ov=ocb.getAttribute('data-oc');
      if(((FB[oid2]||{}).oc||'')===ov)return;
      // 結果的日期由後台的「記結果」事件算(狀態表、查應徵進度同一支)。從沒下文改成別的,就是他說「這張還有下文」:
      // 跟「不對,復原」一樣留 ghost_no,下一輪查應徵進度不會再自動記回沒下文
      press(oid2,{ev:'outcome',data:{s:ov}},(FB[oid2]||{}).oc==='ghost'?{ghost_no:1}:null,'已記成「'+ocLabel(ov)+'」');
      return;}
    var rm=e.target.closest('[data-rm]');
    if(rm){var rid=rm.getAttribute('data-for')||rm.closest('article').getAttribute('data-fid');   // 「要你處理的」那一列的移除沒有卡包著
      FB[rid]=FB[rid]||{};
      var was=rm.getAttribute('data-rm')==='1';
      if(was&&dsBusyWhy(rid)){snack(dsBusyWhy(rid)); return;}
      delete justMarked[rid];
      // 移除:你之前按的確認送出一起作廢(放回來不會又變有效;狀態表的「離開流程」)
      press(rid,was?{ev:'leave'}:null,{rm:was?1:null},was?'已移到「已移除」':'已放回看板',{then:function(){if(was)rvDone(rid,250);}});
      return;}
    var er=e.target.closest('[data-err]');
    if(er){var eid=er.closest('article').getAttribute('data-fid');
      FB[eid]=FB[eid]||{};
      if(dsBusyWhy(eid)){snack(dsBusyWhy(eid)); return;}
      delete justMarked[eid];
      // 出錯了:確認送出一起作廢。原本的心情、階段另存 s0、app0,「出錯了」頁可以放回原處
      var ef=FB[eid], eset={s:'techerr',app:null,live_ok:null,err:null,err_at:today()};
      if(ef.s&&ef.s!=='techerr')eset.s0=ef.s;
      if(ef.app)eset.app0=ef.app;
      press(eid,{ev:'leave'},eset,'已標成「出錯了」（進「出錯了」分頁）',{then:function(){rvDone(eid,250);}});
      return;}
    var ew=e.target.closest('[data-errwhy]');
    if(ew){var wid=ew.closest('article').getAttribute('data-fid'), wv=ew.getAttribute('data-errwhy');
      press(wid,null,{err:(FB[wid]||{}).err===wv?null:wv},null); return;}
    var eb=e.target.closest('[data-errback]');
    if(eb){var bid=eb.closest('article').getAttribute('data-fid'), nf=FB[bid]||{};
      press(bid,null,{s:nf.s0||null,app:nf.app0||nf.app||null,s0:null,app0:null,err:null,err_at:null,live_ok:1},
        '已放回原處'+(nf.app0?'(「'+tabLabel(nf.app0)+'」)':''),{then:function(){rvDone(bid,250);}});
      return;}
    var cop=e.target.closest('[data-catopen]');
    if(cop){var cm=cop.parentNode.querySelector('.catpick-m'); if(cm){cm.hidden=!cm.hidden; moreFit(cop.closest('.more-m'));} return;}
    var cpk=e.target.closest('[data-catpick]');
    if(cpk){var cpid=cpk.closest('article').getAttribute('data-fid'), cpv=cpk.getAttribute('data-catpick');
      press(cpid,null,{cat:cpv||null},cpv?'類別改成「'+cpv+'」':'類別改回照關鍵字');
      return;}
    var b=e.target.closest('.fb-b');
    if(b){var id=b.closest('article').getAttribute('data-fid'),s=b.getAttribute('data-s');
      FB[id]=FB[id]||{};
      var was=FB[id].s, now=(was===s?'':s);
      // 還在流程裡(還沒投出)的卡改成 👎 或 😐:不想投了,一起退出流程(確認送出一起作廢,退回那顆同一條)。
      // 以前卡留在流程裡,agent 照樣替它準備、填表。後台收了才算
      if((now==='dislike'||now==='meh')&&['prep','ready','ship'].indexOf(FB[id].app)>=0){
        var lw=dsBusyWhy(id); if(lw){snack(lw); return;}
        var reviewMode=!!REVIEW;
        press(id,{ev:'leave'},{s:now,app:null,likeprep:null},reviewMode?'':'改成'+(now==='dislike'?'不喜歡':'普通')+',這張一起退出流程了',
          {then:function(r){justMarked[id]=1; if(REVIEW){REVIEW.marked++; REVIEW.last={id:id,s:now}; rvSave(); rvDone(id);}
            if(reviewMode)snack('已標「'+MOOD_WORD[now]+'」，換下一張',function(){undo(r.undo);
              if(REVIEW){REVIEW.marked=Math.max(0,REVIEW.marked-1); REVIEW.last=null;
                var k=REVIEW.ids.indexOf(id); if(k>=0){rvAt(k); return;}}
              renderAll(id);},null,MOOD_HINT[now].split('(')[0]);}});
        return;}
      var prev={s:was,app:FB[id].app,likeprep:FB[id].likeprep};
      FB[id].s=now;
      var autoPrep=false;
      // 👍 就是要投:同時加入準備(自動流程會接著準備、填表)。取消 👍 或改成別的,這一下替他加的也一起收回。
      // 「是 👍 順手加的」記在卡片標記裡(likeprep)跟著存檔:以前只記在頁面記憶體,重整後再取消 👍 就收不回來(#72)。
      if(FLOW.like_to_prep){
        if(now==='like'&&!FB[id].app&&!removed(id))autoPrep=true;
        else if(now!=='like'&&FB[id].likeprep&&FB[id].app==='prep'){delete FB[id].app;}}
      if(now!=='like')delete FB[id].likeprep;
      if(now)justMarked[id]=1; else delete justMarked[id];
      markDirty(id);
      if(patchCard(id)){renderTabs(); refreshBar();}   // 只換那一張,頁面不動
      else renderAll(id);
      // 順手加的那一下另外送:「復原」只收回加入準備,👍 留著
      var prepP=autoPrep?press(id,null,{app:'prep',likeprep:1},REVIEW?'':'也送去準備履歷了,'+AGENT+' 會接著準備'):null;
      if(REVIEW&&now){REVIEW.marked++; REVIEW.last={id:id,s:now}; rvSave(); rvDone(id);   // 一張一張看:標完換下一張
        snack('已標「'+MOOD_WORD[now]+'」，換下一張',function(){rvUndoMood(id,prev,prepP);},null,MOOD_HINT[now].split('(')[0]);}
      return;}
  }
  // 頁首那一行(一張一張看、移除可能已關的)是從清單搬上去的同一組按鈕:點擊走同一份
  $('app').addEventListener('click',appClick); $('pagehd').addEventListener('click',appClick);
  $('app').addEventListener('input',function(e){var ta=e.target.closest('.fb-t');if(!ta)return;autogrow(ta);var id=ta.closest('article').getAttribute('data-fid');FB[id]=FB[id]||{};FB[id].n=ta.value;markDirty(id,'text');});
  $('app').addEventListener('input',function(e){var ta=e.target.closest('.rz-fb');if(!ta)return;autogrow(ta);var id=ta.closest('article').getAttribute('data-fid');FB[id]=FB[id]||{};FB[id].rzfb=ta.value;ta.classList.toggle('has',!!ta.value);markDirty(id,'text');});
  // 答案庫的文字。打字當下不重畫整頁(捲動位置和游標都會跑掉),只就地更新那一列。
  $('app').addEventListener('input',function(e){
    if(e.target.classList&&e.target.classList.contains('ans-find')){ansQuery=e.target.value; ansApplyFilter(); return;}
    var a=e.target.closest('[data-ansk]');
    if(a){var en=ansOf(a.getAttribute('data-ansk')); if(!en)return;
      var af=a.getAttribute('data-ansf')||'v', row=a.closest('.ansrow');
      en[af]=a.value;
      // 改英文:雇主網頁要重打,英文以他打的為準。改中文:英文我送出前照著重翻(tr),雇主網頁一樣要重打。
      if(af==='v'){delete en.tr; ansRefill(en.k);}
      if(af==='zh'){en.tr=1; ansRefill(en.k);}
      // 他動手改問題或答案,就是他看過了:「我推論的」在這一刻拿掉。
      if(af!=='why'){delete en.inf; en.at=today();}
      if(row){var sm=row.querySelector(':scope>summary'), tt=sm.querySelector('.ans-hqt');
        var jg=!!row.closest('.ans-jgrp');
        sm.innerHTML=ansHeadHTML(en,(af==='q'&&(jg||!row.closest('.ans-qgrp')))?(en.q||'(還沒寫問題)'):(tt?tt.textContent:(en.q||'')),jg?false:undefined);
        row.classList.toggle('pend',ansNeed(en));
        // 簡體介面上畫面的字是「现」(zhView 轉過),兩種都要認
        var lm=row.querySelector('.ans-lim'); if(lm&&af==='v'){var ln=wordsOf(en.v);
          lm.textContent=lm.textContent.replace(/([現现]) \d+/,'$1 '+ln); lm.classList.toggle('over',ln>ansLim(en.k));}
        var am=row.querySelector('.ans-meta'); if(am)am.textContent=ansMetaText(en); row.setAttribute('data-txt',ansTxt(en));}
      if(a.classList.contains('ans-ta'))autogrow(a);
      dirty['__ans__']=true; renderTabs(); refreshBar(); scheduleSave(2000);}
  });
  // 答案庫一條改完,面板、有用到這條的卡片(那一行的 ⚠ 與待重打)、⚠ 數字要跟著更新。
  // 打字當下不動畫面(游標會跑掉),等他離開輸入框、而且過了 450ms 才重畫:
  // 他離開輸入框的那一下常常是去按旁邊的按鈕,馬上重畫會把那顆按鈕換掉、那一下點擊就被吃掉。
  // 只換有用到這條(同一個 k)的卡:他可能已經在點別張卡的輸入框了,不能把整頁都換掉。
  var ansStale={};
  function ansMarkStale(k){ansStale[k||'*']=1; setTimeout(ansRefreshIfIdle,450);}
  function ansRefreshIfIdle(){
    var ks=Object.keys(ansStale); if(!ks.length)return;
    var ae=document.activeElement;
    if(ae&&/^(INPUT|TEXTAREA)$/.test(ae.tagName)&&ae.closest('#app'))return;   // 還在打字;他離開時會再來一次
    var all=!!ansStale['*']; ansStale={};
    var ad=document.querySelector('#app .ans-d');
    if(ad){var bx=document.createElement('div'); bx.innerHTML=ansSectionHTML();
      if(bx.firstElementChild){ad.replaceWith(bx.firstElementChild); ansApplyFilter(); autogrowAll(document.querySelector('#app .ans-d'));}}
    document.querySelectorAll('#app article[data-fid]').forEach(function(el){
      var id=el.getAttribute('data-fid'), j=jobOf(id); if(!j)return;
      if(!all){var fm=formOf(j); if(!fm||!(fm.f||[]).some(function(x){return ks.indexOf(x.k)>=0;}))return;}
      var box=document.createElement('div'); box.innerHTML=cardHTML(j);
      var nw=box.firstElementChild; if(nw){el.replaceWith(nw); refreshCard(id); autogrowAll(nw);}});
    renderTabs();
  }
  $('app').addEventListener('change',function(e){
    var at=e.target.closest('[data-ansk]'); if(at)ansMarkStale(at.getAttribute('data-ansk'));
    if(REVIEW&&e.target.hasAttribute('data-rvnoreason')){REVIEW.noreason=e.target.checked; renderApp();}
  });
  $('save-dock').addEventListener('click',function(){saveErr='';refreshBar();doSave();});   // 只剩「再試一次」這個用途
  // 打完字離開輸入框就存,不用等 2 秒。掛在整頁上:「我的想法」不在 #app 裡面,
  // 以前掛在 #app,那幾格離開了也不會存,要乾等計時器。
  document.addEventListener('focusout',function(e){
    var t=e.target; if(t&&(t.tagName==='TEXTAREA'||t.tagName==='INPUT')){flushSave(false); setTimeout(ansRefreshIfIdle,450);}});
  // 切到背景 / 關分頁:iOS 可能直接把分頁回收掉,這時候一定要送出去(keepalive 保證送完)
  document.addEventListener('visibilitychange',function(){if(document.hidden)flushSave(true);});
  // 找缺條件那幾格:打完(離開格子、按 Enter、勾選)就存進設定
  document.addEventListener('change',function(e){
    if(!(e.target.closest&&e.target.closest('#findrow [data-fterm]')))return;
    var terms=readFindTerms(); if(!terms)return;
    fetch('/api/settings/find_terms',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({terms:terms})})
      .then(function(r){return r.json();}).then(function(d){
        if(d.ok)FINDTERMS=terms; else snack(d.msg||'沒存起來,再試一次');}).catch(function(){snack('沒存起來,再試一次');});
  });
  // 找缺「__ 分鐘」那一格:打完(離開格子或按 Enter)才存進設定,不是每打一個字存一次
  document.addEventListener('change',function(e){
    var fm=e.target.closest&&e.target.closest('input[data-findmin]');
    if(fm){var raw=String(fm.value).trim(), v=raw===''?0:Number(raw);
      if(!(Number.isInteger(v)&&v>=0&&v<=999)){snack('找缺時間要寫 1~999 的分鐘數,空著是不限時'); return;}
      fetch('/api/settings/find_minutes',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({minutes:v})})
        .then(function(r){return r.json();}).then(function(d){
          if(d.ok)FINDMIN=v; else snack(d.msg||'沒存起來,再試一次');}).catch(function(){snack('沒存起來,再試一次');});
      }
  });
  // 「跑幾張」那一格:只記在這一頁(重新整理回到全部)。邊打邊改主按鈕上的張數,不重畫(重畫會把鍵盤收掉)。
  document.addEventListener('input',function(e){
    var inp=e.target.closest&&e.target.closest('input[data-runn]'); if(!inp)return;
    var k=inp.getAttribute('data-runn'), v=Math.floor(+inp.value)||0;
    RUNN[k]=v>0?v:0;
    document.querySelectorAll('[data-runn-n="'+k+'"]').forEach(function(sp){
      var t=+sp.getAttribute('data-total'); sp.textContent=RUNN[k]&&RUNN[k]<t?RUNN[k]:t;});
  });
  window.addEventListener('pagehide',function(){flushSave(true);});
  // 關頁前:先送出去。只有「確定存不起來」(剛才就失敗了、或這台根本不能存)才攔他。
  window.addEventListener('beforeunload',function(e){
    if(unsavedCount()>0)flushSave(true);
    if(((saveErr||!canSave)&&unsavedCount()>0)||CFGDIRTY){e.preventDefault();e.returnValue='';}   // 設定頁改了沒按儲存也攔
  });

  // ---- 捲動狀態:分頁列縮成一列 + 回頂鈕 ----
  (function(){
    var tt=document.createElement('button'); tt.id='totop'; tt.type='button';
    tt.title='回到最上面'; tt.innerHTML=ic('arrow-up');
    tt.addEventListener('click',function(){window.scrollTo({top:0,behavior:'smooth'});});
    document.body.appendChild(tt);
    var tick=false;
    // 捲過一段才出現回頂鈕;進出用不同門檻(遲滯),頁面本來就沒多高就不出現
    function setScrolled(on){document.body.classList.toggle('scrolled',on);}
    function onScroll(){ if(tick)return; tick=true;
      requestAnimationFrame(function(){tick=false;
        var y=window.pageYOffset||document.documentElement.scrollTop;
        var room=document.documentElement.scrollHeight-window.innerHeight;
        var on=document.body.classList.contains('scrolled');
        if(room<260){ if(on)setScrolled(false); return; }
        if(!on&&y>160)setScrolled(true);
        else if(on&&y<90)setScrolled(false);
        dodge();
      });}
    // 回頂鈕底下剛好是按鈕、輸入框(卡片的表態、結果)時先讓開:淡掉、點不到,捲開了再出現
    function dodge(){var r=tt.getBoundingClientRect(), hit=false;
      if(r.width)[[.5,.5],[.1,.1],[.9,.1],[.1,.9],[.9,.9]].forEach(function(p){
        document.elementsFromPoint(r.left+r.width*p[0],r.top+r.height*p[1]).forEach(function(el){
          if(el!==tt&&!tt.contains(el)&&el.closest('button,a[href],input,select,textarea,summary,label'))hit=true;});});
      tt.classList.toggle('dodge',hit);}
    window.addEventListener('scroll',onScroll,{passive:true}); onScroll();
    var _sv=null;   // 捲動位置防抖存,不要每一幀都寫
    window.addEventListener('scroll',function(){clearTimeout(_sv);_sv=setTimeout(saveView,400);},{passive:true});
  })();
  // ---- 上傳:卡片的「📎 這張用自己的檔」;檔案本身就是 PUT 的 body(不用 multipart) ----
  // 上傳時保留原檔名,只拿掉會變成路徑的字元;副檔名統一小寫(伺服器照副檔名判斷能不能收)
  function uploadName(name,fallbackExt){
    var n=String(name||'').split(/[\\/]/).pop().replace(/[\x00-\x1f]/g,'').replace(/^\.+/,'').trim();
    var m=n.match(/^(.*?)(\.[A-Za-z0-9]+)$/);
    return m&&m[1]?m[1]+m[2].toLowerCase():(n||'file')+fallbackExt;}
  function putFile(url,file){
    return fetch(url,{method:'PUT',body:file}).then(function(r){return r.json().then(function(d){
      if(!r.ok||!d.ok)throw new Error(d.msg||('http '+r.status)); return d;});});
  }
  function customizeModalHTML(url,files,only){
    var rows=(files||[]).map(function(x){var checked=only?x.id===only:!!x.default_checked;
      return '<div class="cust-pick"><label><input type="checkbox" data-custom-select="'+escA(x.id)+'"'+(checked?' checked':'')+'> '+
        esc(x.kind==='resume'?'履歷':'附件')+'：'+esc(x.name)+'</label><span class="cust-pick-skill">'+
        (x.skill?(esc(x.skill_name||fileName(x.skill))):'產品附的通用規則')+'</span>'+
        (x.status?'<span class="cust-pick-state">'+esc(x.status==='review'?'等你看':x.status==='accepted'?'已收下':x.status==='rework'?'退回重寫':x.status==='working'?'正在客製':x.status)+'</span>':'')+
        '<label class="cust-b">上傳自己的客製 PDF<input type="file" accept="application/pdf,.pdf" data-custom-upload="'+escA(x.id)+'" data-custom-url="'+escA(url)+'" hidden></label></div>';}).join('');
    return '<div class="rzm-box customize-box"><button class="rzm-x" type="button">'+ic('x')+' 關閉</button><h3>要客製哪些檔？</h3>'+
      '<p>預設勾選有指定改履歷的規則的檔；其他檔也可以臨時加進來。直接上傳自己的客製 PDF 會算已收下。</p>'+
      (rows||'<p>這張卡目前沒有可以投了的履歷或附件。</p>')+
      '<div class="cust-modal-actions"><button class="stage-b adv" type="button" data-customize-start="'+escA(url)+'"'+(files&&files.length?'':' disabled')+'>開始客製勾選的檔</button></div></div>';
  }
  function openCustomize(url,only){
    fetch('/api/customize/files?u='+encodeURIComponent(url)).then(function(r){return r.json().then(function(d){if(!r.ok||!d.ok)throw new Error(d.msg||('http '+r.status));return d;});})
      .then(function(d){modal(customizeModalHTML(url,d.files||[],only),'');})
      .catch(function(err){snack('讀不到這張卡的檔案('+err.message+'),重新整理再試一次');});
  }
  function customAction(url,item,op,feedback,button){
    if(op==='reject'&&!feedback){snack('寫一下哪裡不對，再退回重寫');return;}
    if(button)button.disabled=true;
    fetch('/api/customize',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({op:op,url:url,item:item,feedback:feedback||''})})
      .then(function(r){return r.json().then(function(d){if(!r.ok||!d.ok)throw new Error(d.msg||('http '+r.status));return d;});})
      .then(function(){snack(op==='accept'?'收下了，要寄的檔案正在換成客製版':op==='reject'?'退回重寫，下一輪會帶上你的回饋':
        (button&&button.hasAttribute('data-cust-orphan'))?'舊的客製紀錄清掉了':'改回原始檔');askShip(url);syncFromServer();})
      .catch(function(err){snack(err.message);if(button)button.disabled=false;});
  }
  // 客製對照:原檔預覽與客製檔各自能放大看(zoom 是 source/custom),再回到對照(from 是剛才放大的那一邊,焦點回它的放大鈕)
  var CUSTOM_DIFF=null;
  function custDiffShow(zoom,from){var s=CUSTOM_DIFF; if(!s)return;
    var t=document.querySelector('#rzmodal .custom-compare-text'); if(t)s.textOpen=t.open;
    var img=s.sourceUrl&&!s.noSource?'<img class="custom-compare-image" src="'+escA(s.sourceUrl)+'" alt="原檔排版預覽圖">':'';
    function zb(side,label,ok){return '<button class="cust-b" type="button" data-cust-diff-zoom="'+side+'"'+(ok?'':' disabled')+'>放大'+label+'</button>';}
    if(zoom)modal('<div class="rzm-box custom-diff-box"><div class="custom-compare-bar"><button class="cust-b" type="button" data-cust-diff-back="'+zoom+'">'+ic('arrow-left')+' 回到對照</button>'+
      '<button class="rzm-x" type="button">'+ic('x')+' 關閉</button></div><h3>'+esc(s.name)+' · '+(zoom==='source'?'原檔排版預覽':'客製檔案')+'</h3>'+
      (zoom==='source'?'<div class="custom-compare-full">'+img+'</div>':'<iframe class="rzm-pdf" src="'+escA(s.customUrl)+'" title="客製檔案放大預覽"></iframe>')+'</div>','');
    else modal('<div class="rzm-box custom-diff-box"><button class="rzm-x" type="button">'+ic('x')+' 關閉</button><h3>'+esc(s.name)+' · 原檔與客製版對照</h3>'+
      '<div class="custom-compare-columns"><section><h4>原檔排版預覽</h4>'+zb('source','原檔預覽',!!img)+(img||'<p>這份原檔沒有可顯示的排版預覽。</p>')+'</section>'+
      '<section><h4>'+(/\.pdf$/i.test(s.path)?'客製 PDF':'客製檔案')+'</h4>'+zb('custom','客製檔案',!!s.customUrl)+
      (s.customUrl?'<iframe class="custom-compare-pdf" src="'+escA(s.customUrl)+'" title="客製檔案預覽"></iframe>':'<p>目前找不到客製檔案，請關閉後重新開啟對照。</p>')+'</section></div>'+
      '<details class="custom-compare-text"'+(s.textOpen?' open':'')+'><summary>查看原始文字差異（含格式標記）</summary><pre>'+esc(s.diff)+'</pre></details></div>','');
    var image=document.querySelector('#rzmodal .custom-compare-image');
    if(image)image.onerror=function(){s.noSource=true; image.outerHTML='<p>原檔目前沒有排版預覽圖；這不代表原檔沒有內容。</p>';
      var b=document.querySelector('#rzmodal [data-cust-diff-zoom="source"]'); if(b)b.disabled=true;};
    var f=from&&document.querySelector('#rzmodal [data-cust-diff-zoom="'+from+'"]'); if(f&&!f.disabled)f.focus({preventScroll:true});}
  document.addEventListener('change',function(e){
    var inp=e.target.closest&&e.target.closest('input[data-custom-upload]'); if(!inp||!inp.files||!inp.files[0])return;
    var u=inp.getAttribute('data-custom-url'), item=inp.getAttribute('data-custom-upload'), f=inp.files[0];
    snack('上傳中…');
    putFile('/api/card-file?u='+encodeURIComponent(u)+'&item='+encodeURIComponent(item)+'&name='+encodeURIComponent(f.name),f)
      .then(function(){closeModal();snack('已收下「'+f.name+'」，要寄的檔案正在重建'); askShip(u); syncFromServer();})
      .catch(function(err){snack('上傳失敗:'+err.message);});
  });
  document.addEventListener('click',function(e){
    var open=e.target.closest&&e.target.closest('[data-cust-open]');
    if(open){openCustomize(open.getAttribute('data-cust-open'),open.getAttribute('data-cust-only')||'');return;}
    var start=e.target.closest&&e.target.closest('[data-customize-start]');
    if(start){var url=start.getAttribute('data-customize-start'), selected=Array.prototype.slice.call(document.querySelectorAll('#rzmodal [data-custom-select]:checked')).map(function(x){return x.getAttribute('data-custom-select');});
      if(!selected.length){snack('至少勾選一份檔案');return;} closeModal(); startRun('customize',{url:url,items:selected},null); snack('客製工作已送出');return;}
    var action=e.target.closest&&e.target.closest('[data-cust-action]');
    if(action){var row=action.closest('.cust-doc'), note=row&&row.querySelector('[data-cust-feedback]');
      customAction(action.getAttribute('data-cust-url'),action.getAttribute('data-cust-item'),action.getAttribute('data-cust-action'),note?note.value.trim():'',action);return;}
    var diff=e.target.closest&&e.target.closest('[data-cust-diff]');
    // 等回應的時候他切了分頁或開了別的對話框:畫面已經不是按下去的那個,回應到了也不開窗蓋掉它
    if(diff){var diffTab=active;
      fetch('/api/customize/diff?u='+encodeURIComponent(diff.getAttribute('data-cust-url'))+'&item='+encodeURIComponent(diff.getAttribute('data-cust-diff')))
      .then(function(r){return r.json().then(function(d){if(!r.ok||!d.ok)throw new Error(d.msg||('http '+r.status));return d;});})
      .then(function(d){var ov=document.getElementById('rzmodal'); if(active!==diffTab||(ov&&ov.style.display==='flex'))return;
        var item=diff.getAttribute('data-cust-diff'), parts=String(item).split(':'), kind=parts.shift(), lang=parts.pop(), id=parts.join(':');
        var entry=((FB[diff.getAttribute('data-cust-url')]||{}).custom_docs||{})[item]||{}, path=entry.candidate_path||entry.path||'';
        CUSTOM_DIFF={name:d.name,diff:d.diff,path:path,textOpen:false,noSource:false,
          sourceUrl:(kind==='resume'||kind==='attachment')&&id&&lang?'/api/source-preview?kind='+encodeURIComponent(kind)+'&id='+encodeURIComponent(id)+'&lang='+encodeURIComponent(lang):'',
          customUrl:path?'/api/file?path='+encodeURIComponent(path):''};
        custDiffShow('');})
      .catch(function(err){snack('讀不到差異('+err.message+'),重新整理再試一次');});return;}
    var zoom=e.target.closest&&e.target.closest('[data-cust-diff-zoom]');
    if(zoom){if(!zoom.disabled)custDiffShow(zoom.getAttribute('data-cust-diff-zoom'));return;}
    var back=e.target.closest&&e.target.closest('[data-cust-diff-back]');
    if(back){custDiffShow('',back.getAttribute('data-cust-diff-back'));return;}
  });
  // 卡住的頁面由明確點選交給使用者;其他狀態在看板看程式直接截的圖。
  // 「👀 看現在的頁面」:卡上、「這一頁要你處理的」那一行、填好時的通知都叫這一支,不用他去找卡
  function openLive(id){
    fetch('/api/live',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({u:id})})
      .then(function(r){return r.json();}).then(function(d){if(!d.ok){snack(d.msg||'接不上頁面');return;}
        if(d.handoff)snack(d.msg); else openShot(id);})
      .catch(function(){snack('接不上頁面,再試一次');});
  }
  // 截 agent 開著的那一頁:用 agent 的瀏覽器、接不回來會把卡改成要重填,伺服器只收 POST
  function shotOf(jid){return fetch('/api/live/shot',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({u:jid})});}
  function openShot(jid){
    var j=jid&&jobOf(jid);
    modal('<div class="rzm-box ap-shotbox"><button class="rzm-x" type="button">'+ic('x')+' 關閉</button>'+
      '<p class="ap-shotttl">'+esc(j?cardName(j):'')+'</p><p class="ap-shotmsg" id="ap-shotmsg">'+ic('hourglass')+' 正在截 '+esc(AGENT)+' 開著的那一頁…</p></div>','');
    var every=4;
    shotOf(jid).then(function(r){
      if(r.status===404)throw new Error('gone');
      if(!r.ok)return r.text().then(function(t){throw new Error(t||('http '+r.status));});
      every=+(r.headers.get('X-Refresh')||4);
      return r.blob();
    }).then(function(b){var el=$('ap-shotmsg'); if(!el)return;
      var img=document.createElement('img'); img.className='rzm-pg'; img.alt='幫你填表頁面現在的樣子'; img.src=URL.createObjectURL(b);
      el.replaceWith(img);
      // 「現在的頁面」開著就每幾秒重截一次:agent 還在填時看得到它填到哪(關掉彈窗就停)
      // 重截失敗時舊圖留著,但要標是幾點的畫面、之後截不到(以前舊圖一直當成「現在的頁面」);
      // 頁面不在了、或連續三次截不到就不再重截(以前每幾秒一直叫伺服器截)。再截到就拿掉標示
      if(every>0)(function(){var fails=0, at=new Date(), note=null;
        var hm=function(d){return ('0'+d.getHours()).slice(-2)+':'+('0'+d.getMinutes()).slice(-2)+':'+('0'+d.getSeconds()).slice(-2);};
        (function again(){setTimeout(function(){if(!img.isConnected)return;
          shotOf(jid).then(function(r){
            if(r.ok)return r.blob();
            return r.text().then(function(t){throw {gone:r.status===404,msg:t};});})
          .then(function(b2){if(!img.isConnected)return; URL.revokeObjectURL(img.src); img.src=URL.createObjectURL(b2);
            at=new Date(); fails=0; if(note){note.remove(); note=null;} again();})
          .catch(function(e){if(!img.isConnected)return; fails++; var stop=!!(e&&e.gone)||fails>=3;
            if(!note){note=document.createElement('p'); note.className='ap-shotmsg bad'; img.before(note);}
            note.textContent='⚠ 下面是 '+hm(at)+' 的畫面,之後截不到'+
              (e&&e.gone?':那一頁已經不在了('+AGENT+' 的瀏覽器工作區被關掉了)':(e&&e.msg?'('+String(e.msg).slice(0,80)+')':''))+
              (stop?'。不再自動更新,要再看就關掉重按「看頁面」。':'');
            if(!stop)again();});
        },every*1000);})();})();
    }).catch(function(err){var el=$('ap-shotmsg'); if(!el)return; el.classList.add('bad');
      // 那一頁不在了(工作區被關掉):講清楚,並在這裡直接給重填,不用關掉彈窗再去卡上找
      if(err.message==='gone'&&jid){el.textContent=AGENT+' 填這張時開著的那一頁已經不在了('+AGENT+' 的瀏覽器工作區被關掉了)。要再看,讓它重填一次。';
        var b2=document.createElement('button'); b2.type='button'; b2.className='stage-b adv'; b2.setAttribute('data-apshot-refill',jid);
        b2.textContent='▶ 讓 '+AGENT+' 重填這張'; el.after(b2);}
      else el.textContent=err.message;});
  }
  document.addEventListener('click',function(e){var b=e.target.closest&&e.target.closest('[data-livego]'); if(!b)return;
    openLive(b.getAttribute('data-livego'));});
  document.addEventListener('click',function(e){var b=e.target.closest&&e.target.closest('[data-apshot-refill]'); if(!b)return;
    closeModal(); startRun('apply',{stage:'fill',url:b.getAttribute('data-apshot-refill')},null); snack(AGENT+' 重填這一張,好了會再告訴你');});
  // ---- 🔗 同一家公司兩個名字(「甲科技」「甲科技股份有限公司」):在看板上直接併 ----
  // 寫進設定的公司別名(board.company_alias,原本就有、以前只能手改 jobsalvo.json),存完重新載入。
  // 候選照「兩個名字共有的最長一段字」排,同一家通常排在最前面。
  function _lcs(a,b){a=a.toLowerCase();b=b.toLowerCase();var m=0;
    for(var i=0;i<a.length;i++)for(var j=0;j<b.length;j++){var k=0;while(a[i+k]&&a[i+k]===b[j+k])k++; if(k>m)m=k;} return m;}
  function mergeModal(co){
    var names={}; jobs.forEach(function(j){var c=companyOf(j); if(c!==co&&c!=='其他')names[c]=(names[c]||0)+1;});
    var list=Object.keys(names).map(function(n){return {n:n,k:_lcs(n,co),c:names[n]};})
      .sort(function(a,b){return b.k-a.k||b.c-a.c||a.n.localeCompare(b.n);});
    modal('<div class="rzm-box merge-box"><button class="rzm-x" type="button">'+ic('x')+' 關閉</button>'+
      '<h3>「'+esc(co)+'」跟哪一家是同一家?</h3><p class="cfg-help">選了之後,「'+esc(co)+'」的缺都會排在那一家底下(存在設定的公司別名,'+ic('settings')+' 設定裡可以拿掉)。</p>'+
      '<input class="cfg-in merge-q" type="search" placeholder="搜公司名" data-mergeq="1">'+
      '<div class="merge-list">'+list.map(function(x){return '<button class="merge-opt" type="button" data-comerge-to="'+escA(x.n)+'" data-comerge-from="'+escA(co)+'"'+
        ' data-n="'+escA(x.n.toLowerCase())+'"><span>'+esc(x.n)+'</span><b>'+x.c+' 張</b></button>';}).join('')+'</div></div>','');
  }
  // 合併/分開會存一次設定:設定頁有沒存的改動時先擋,不然會連他還沒按儲存的改動一起存進去
  function mergeBlocked(){
    if(CFGDIRTY)snack('設定頁有改動還沒存,先存或放棄再合併',null,{label:'去設定頁',fn:function(){switchTab('cfg');}});
    return CFGDIRTY;}
  function mergeInto(from,to){
    if(mergeBlocked())return;
    snack('存進設定中…');
    cfgLoad(function(){
      CFGW.board=CFGW.board||{}; var al=Object.assign({},CFGW.board.company_alias||{});
      al[String(from).toLowerCase()]=to; CFGW.board.company_alias=al; CFGDIRTY=true;
      // 存完不重新載入:重拿後台照新別名算的公司名、重畫就好
      cfgSave(false).then(function(){
        refreshJobs().then(function(){snack('「'+from+'」併進「'+to+'」了',function(){mergeUndo(from);});});
      }).catch(function(err){snack('沒存成('+err.message+'),再按一次;一直不行就重新整理');});
    });
  }
  function mergeUndo(from){if(mergeBlocked())return; cfgLoad(function(){var al=Object.assign({},(CFGW.board||{}).company_alias||{}); delete al[String(from).toLowerCase()];
    CFGW.board.company_alias=al; CFGDIRTY=true;
    cfgSave(false).then(function(){return refreshJobs();}).then(function(){snack('已分開');});});}
  // 公司名、落在封鎖名單哪一條是後台照設定的公司別名算的:改了別名就重拿職缺和下一步再畫
  function refreshJobs(){
    return Promise.all([fetch('/api/jobs').then(function(r){return r.json();}),fetch('/api/next').then(function(r){return r.json();})])
      .then(function(x){pullJobs(x[0]); if(x[1]&&typeof x[1]==='object')NEXT=x[1]; LAZY={}; ORD2={}; renderAll();});}
  document.addEventListener('click',function(e){
    var m=e.target.closest&&e.target.closest('[data-comerge]'); if(m){e.preventDefault(); mergeModal(m.getAttribute('data-comerge')); return;}
    var t=e.target.closest&&e.target.closest('[data-comerge-to]');
    if(t){closeModal(); mergeInto(t.getAttribute('data-comerge-from'),t.getAttribute('data-comerge-to'));}
  });
  document.addEventListener('input',function(e){if(!e.target.matches||!e.target.matches('[data-mergeq]'))return;
    var q=e.target.value.trim().toLowerCase();
    document.querySelectorAll('#rzmodal .merge-opt').forEach(function(b){b.hidden=!!q&&b.getAttribute('data-n').indexOf(q)<0;});});
  // ---- ▶ 答案一次確認完 ----
  // 答案要他確認的,以前散在每張卡的「⚠ 1 條答案等你確認 → 去答案庫看」,要一張一張點、一條一條展開。
  // 這裡一次一條:看題目、看我推論的、改或直接 ✓,確認一條就放行用到它的每一張表單。
  var ANSQ=null, ANSWER_DRAFT_KEY='jobsalvo_answer_drafts_v1', ANSWER_DRAFT={};
  try{var _answerDrafts=JSON.parse(localStorage.getItem(ANSWER_DRAFT_KEY)||'{}');
    if(_answerDrafts&&typeof _answerDrafts==='object'&&!Array.isArray(_answerDrafts))ANSWER_DRAFT=_answerDrafts;}catch(e){}
  function ansQDraftKey(k,f){return JSON.stringify([String(k),f]);}
  function ansQSaveDrafts(){try{if(Object.keys(ANSWER_DRAFT).length)localStorage.setItem(ANSWER_DRAFT_KEY,JSON.stringify(ANSWER_DRAFT));
    else localStorage.removeItem(ANSWER_DRAFT_KEY);}catch(e){}}
  function ansQHasDraft(k){var e=ansOf(k); return !!e&&Object.prototype.hasOwnProperty.call(ANSWER_DRAFT,ansQDraftKey(k,ansBi(e)?'zh':'v'));}
  function ansQDraftValue(k,e){var f=ansBi(e)?'zh':'v',key=ansQDraftKey(k,f);
    return Object.prototype.hasOwnProperty.call(ANSWER_DRAFT,key)?ANSWER_DRAFT[key]:(e[f]||'');}
  function ansQDraftKeys(){var out=[],seen={};
    Object.keys(ANSWER_DRAFT).forEach(function(key){var pair; try{pair=JSON.parse(key);}catch(e){return;}
      if(!Array.isArray(pair)||pair.length!==2||typeof pair[0]!=='string'||(pair[1]!=='zh'&&pair[1]!=='v'))return;
      var k=pair[0],e=ansOf(k); if(e&&pair[1]===(ansBi(e)?'zh':'v')&&!seen[k]){seen[k]=1;out.push(k);}});
    return out;}
  function ansQClearDraft(k,f){delete ANSWER_DRAFT[ansQDraftKey(k,f)]; ansQSaveDrafts();}
  // 這條確認了能放行幾張還沒投出的表單:排序和視窗上的「這條解掉 N 張」都看它
  function ansFrees(k){return ansUsers(k).filter(function(u){return !u.lock;}).length;}
  // 擋住最多張的排最前面(同樣多的照原本順序)
  // hist:看過的順序(上一條往回走);snap:這一輪動到的那幾條動之前的樣子(結束時「復原」整批放回)
  function ansQStart(){var ks=ansTodo().map(function(e){return e.k;});
    ansQDraftKeys().forEach(function(k){if(ks.indexOf(k)<0)ks.push(k);});
    if(!ks.length){snack('沒有等你確認的答案');return;}
    ks=ks.map(function(k,i){return [k,i,ansFrees(k)];}).sort(function(a,b){return (b[2]-a[2])||(a[1]-b[1]);}).map(function(x){return x[0];});
    ANSQ={ks:ks,i:0,done:0,hist:[],snap:{}}; ansQRender();}
  // 結束(看完、按結束、Esc、點外面都走這裡):確認了幾條就給「復原」,把這一輪確認的整批放回待確認
  function ansQEnd(){ansQKeep(); var q=ANSQ, n=q?q.done:0, bi=[].indexOf.call(document.querySelectorAll('[data-ansq]'),_modalBack);
    ANSQ=null; closeModal(); renderAll(); refreshBar();
    // renderAll 把開啟鈕重畫成新的一顆,焦點會掉到頁面本體:還給重畫後同一位置的那顆
    var bs=document.querySelectorAll('[data-ansq]'), b=bs[bi]||[].filter.call(bs,function(x){return x.checkVisibility();})[0];
    if(b&&document.activeElement===document.body)b.focus({preventScroll:true});
    if(n)snack('確認了 '+n+' 條',function(){ansQUndo(q.snap);});}
  function ansQUndo(snap){var ks=Object.keys(snap);
    ks.forEach(function(k){var e=ansOf(k), was=clone(snap[k]); if(!e)return;
      var changed=String(e.zh||'')!==String(was.zh||'')||String(e.v||'')!==String(was.v||'');
      Object.keys(e).forEach(function(x){if(!(x in was))delete e[x];}); Object.assign(e,was);
      if(changed)ansRefill(k);});   // 改過字的放回原字:用到它的表單照樣要重打
    dirty['__ans__']=true; scheduleSave(300); renderAll(); refreshBar(); snack('放回了 '+ks.length+' 條,又在等你確認');}
  function ansQRender(){
    if(!ANSQ)return;
    if(!ANSQ.back)while(ANSQ.i<ANSQ.ks.length&&!ansNeed(ansOf(ANSQ.ks[ANSQ.i]))&&!ansQHasDraft(ANSQ.ks[ANSQ.i]))ANSQ.i++;
    ANSQ.back=false;
    var k=ANSQ.ks[ANSQ.i]; if(k===undefined){ansQEnd(); return;}
    var e=ansOf(k), bi=ansBi(e), f=bi?'zh':'v', em=ansEmpty(e), us=ansUsers(k), live=us.filter(function(u){return !u.lock;});
    var val=ansQDraftValue(k,e);
    // 確認了會套到哪幾張:寫在確認鈕上面,跟共用／只給這個職缺放在一起
    var reach=live.length?'會套用到 '+live.length+' 張:'+live.slice(0,3).map(function(u){return esc(cardName(u.j));}).join('、')+(live.length>3?' 等':'')
      :us.length?'用到它的都已投出,只留著備用':'還沒有表單在用';
    var seg=function(v,t){var on=!!e.pj===!!v; return '<button class="vd-b'+(on?' on':'')+'" type="button" data-anspj="'+escA(k)+'" data-pjv="'+v+'" aria-pressed="'+on+'">'+t+'</button>';};
    modal('<div class="rzm-box ansq-box"><button class="rzm-x" type="button">'+ic('x')+' 結束</button>'+
      '<div class="ansq-pos">第 '+(ANSQ.i+1)+' / '+ANSQ.ks.length+' 條</div>'+
      '<h3 class="ansq-q">'+esc(e.q||'(沒寫問題)')+'</h3>'+
      (e.ev?'<div class="ansq-use ansq-ev">'+evLink(e.ev.u,e.ev.f,'看原表單截圖')+'</div>':'')+
      (e.why?'<div class="ansq-why">'+esc(AGENT)+' 的依據:'+esc(e.why)+'</div>':'')+
      '<textarea class="cfg-in ansq-ta" rows="2" data-ansqv="'+escA(k)+'" aria-label="答案" placeholder="'+(bi?'用'+RL+'寫就好,送出前照著翻成'+FL:'答案')+'">'+esc(val)+'</textarea>'+
      (bi&&e.v?'<div class="ansq-en">'+FL+'(送出用):'+esc(e.v)+'</div>':'')+
      '<div class="ansq-scope"><span class="vd-seg" role="group" aria-label="這個答案給誰用">'+seg(0,'共用')+seg(1,'只給這個職缺')+'</span>'+
        '<span class="ansq-reach">'+reach+'</span></div>'+
      '<div class="ansq-acts"><button class="stage-b adv" type="button" data-ansq-ok="1">'+ic('check')+(em?' 用這個答案':' 這樣可以')+'</button>'+
      '<button class="stage-b" type="button" data-ansq-skip="1">先跳過</button>'+
      (ANSQ.hist.length?'<button class="stage-b back" type="button" data-ansq-prev="1">'+ic('chevron-left')+' 上一條</button>':'')+
      '<span class="ansq-keys">⌘ 或 Ctrl + Enter 確認</span></div></div>','ansq',{focus:'[data-ansqv]'});
    // 答案框長到看得到全文:看完才按得到下面的確認;游標放在最後,Enter 是換行
    var ta=document.querySelector('#rzmodal [data-ansqv]'); if(ta){autogrow(ta); ta.setSelectionRange(ta.value.length,ta.value.length);}
  }
  // 框裡改了還沒確認的字先留著:切共用／只給這個職缺、跳過、上一條重畫都不會丟
  function ansQKeep(){var ta=document.querySelector('#rzmodal [data-ansqv]'); if(!ANSQ||!ta)return;
    var k=ta.getAttribute('data-ansqv'), e=ansOf(k); if(!e)return;
    var f=ansBi(e)?'zh':'v',key=ansQDraftKey(k,f);
    if(ta.value!==String(e[f]||''))ANSWER_DRAFT[key]=ta.value; else delete ANSWER_DRAFT[key];
    ansQSaveDrafts();}
  function ansQGo(next){ansQKeep();
    if(next){ANSQ.hist.push(ANSQ.i); ANSQ.i++;} else if(ANSQ.hist.length){ANSQ.i=ANSQ.hist.pop(); ANSQ.back=true;}
    ansQRender();}
  // 鍵盤一條一條往下:焦點在按鈕或連結上時交給瀏覽器(不然按一次動兩次)。確認一律 ⌘/Ctrl + Enter:答案框裡 Enter 是換行,
  // 框外單按 Enter 也不確認(焦點掉到框外時多按一次就會確認下一條還沒讀的)
  document.addEventListener('keydown',function(e){
    var ov=document.getElementById('rzmodal'); if(!ANSQ||!ov||ov.style.display!=='flex')return;
    var a=document.activeElement, tag=a&&a.tagName, inBox=tag==='TEXTAREA';
    if(tag==='BUTTON'||tag==='A'||tag==='INPUT'||tag==='SELECT')return;
    var go=e.key==='Enter'&&(e.metaKey||e.ctrlKey)?'[data-ansq-ok]':e.key==='ArrowRight'&&!inBox?'[data-ansq-skip]':'';
    var b=go&&ov.querySelector(go); if(!b)return;
    e.preventDefault(); b.click();});
  document.addEventListener('input',function(e){if(ANSQ&&e.target.matches&&e.target.matches('#rzmodal [data-ansqv]')){ansQKeep();autogrow(e.target);}});
  document.addEventListener('click',function(e){
    if(e.target.closest&&e.target.closest('[data-ansq]')){e.preventDefault(); ansQStart(); return;}
    if(!ANSQ)return;
    if(e.target.closest('#rzmodal .rzm-x')||e.target.id==='rzmodal'){ansQEnd(); return;}
    if(e.target.closest('[data-ansq-skip]')){ansQGo(true); return;}
    if(e.target.closest('[data-ansq-prev]')){ansQGo(false); return;}
    var pj=e.target.closest('#rzmodal [data-anspj]');
    if(pj){if(pj.getAttribute('aria-pressed')==='true')return;
      ansQKeep(); ansTogglePj(pj.getAttribute('data-anspj')); ANSQ.back=true; ansQRender(); return;}
    if(e.target.closest('[data-ansq-ok]')){
      var ta=document.querySelector('#rzmodal [data-ansqv]'), k=ta.getAttribute('data-ansqv'), en=ansOf(k); if(!en)return;
      var f=ansBi(en)?'zh':'v', val=ta.value.trim();
      if(!val){snack('先寫答案'); ta.focus(); return;}
      if(!(k in ANSQ.snap))ANSQ.snap[k]=clone(en);
      if(val!==String(en[f]||'').trim()){   // 改了:跟常用答案裡直接改同一套(改中文 → 英文待重翻、還沒送出的表單待重打)
        en[f]=val; if(f==='zh')en.tr=1; else delete en.tr; ansRefill(k); delete en.inf; delete en.rv; en.at=today(); dirty['__ans__']=true;}
      else ansConfirm(en);
      ansQClearDraft(k,f);
      scheduleSave(900); renderTabs(); ANSQ.done=Object.keys(ANSQ.snap).length; ANSQ.hist.push(ANSQ.i); ANSQ.i++; ansQRender();}
  });
  // ---- 履歷檢視:Esc 關掉,開著時背景不跟著捲 ----
  document.addEventListener('keydown',function(e){
    if(e.key!=='Escape')return; var ov=document.getElementById('rzmodal');
    if(ov&&ov.style.display==='flex'){if(ANSQ)ansQEnd(); else closeModal();}});

  // ---- 「正在準備」最上面的履歷欄 ----
  function renderCuts(){var cb=$('cutbar'); if(cb)cb.innerHTML=cutsSectionHTML();}
  // ---- 📣 回報:agent 做不到、需要使用者處理的事(tools/agent_report.py 寫進 FB.__inbox__) ----
  // 找缺、跑準備區、代投都交給 agent 之後,它碰到的問題不能只寫在紀錄檔裡。放在每一頁最上面;跟其他開合同一個元件,有待處理的只在標題亮 ⚠。
  // 回報來源是存在資料裡的代號(舊的回報也是這樣存的);畫面上照 GLOSSARY 現在的叫法顯示
  // 來源代號 → [現在的叫法, 去哪一頁](後台 agent_report.FROM,cfg.inbox_from)
  var IB_FROM=CFG.inbox_from||{};
  function inboxList(){return Array.isArray(FB['__inbox__'])?FB['__inbox__']:[];}
  // 要你處理的:後台算(agent_report.todo,下一步的 __inbox__;agent 自己寫、又沒有程式自己截的那一頁的不算,#315)
  function inboxTodo(it){return ((NEXT.__inbox__||{}).todo||[]).indexOf(it.id)>=0;}
  // 回報是 agent 的原話:顯示前把履歷代號(zh/nocex 這種,語言/履歷)換成履歷名稱與語言,舊稱換成 GLOSSARY 現稱。資料照原樣存
  function ibText(s){return String(s||'').replace(/\b([a-z]{2})\/([A-Za-z0-9_-]+)\b/g,function(m,l,v){
      return RESUMES.some(function(r){return r.id===v;})?resumeName(v)+' · '+langLabel(l):m;})
    .replace(/偏好筆記/g,'你的喜好').replace(/按「幫你填表」/g,'按卡上的「讓 '+AGENT+' 填這張」');}   // 「幫你填表」只是流程名,畫面上沒有這顆按鈕
  // 沒附截圖的那幾則:看板上現成的重跑入口,重跑一次就會有程式自己截的畫面。照回報從哪個流程來:
  // 全部同步、查應徵進度(有卡就只查那張)、讓 Agent 重填那張、重新準備那張;都沒有就照實寫 agent 下一輪會重查
  function ibRerunHTML(it){var pg=(IB_FROM[it.from]||[])[1]||inboxTab(it), app=it.job?(FB[it.job]||{}).app:'';
    var b=function(v,t){return '<button class="ap-undo" type="button" data-ibrerun="'+escA(v)+'">'+t+'</button>';};
    if(pg==='cfg')return b('sync','全部同步');
    if(pg==='sent')return b('replies|'+(app==='sent'?it.job:''),'查應徵進度');
    if(app==='ship')return b('apply|'+it.job,'讓 '+esc(AGENT)+' 重填這張');
    if(app==='prep')return b('prep|'+it.job,'重新準備這張');
    return '<span class="ans-meta">'+esc(AGENT)+' 下一輪會重查</span>';}
  function ibSrc(it){return (IB_FROM[it.from]||[])[0]||it.from||AGENT;}
  function inboxRowHTML(it,grouped){
    var id=escA(it.id), j=it.job?jobOf(it.job):null, when=String(it.at||'').replace('T',' ').slice(5,16), todo=inboxTodo(it), nv=!todo&&!it.info;
    var msg=ibText(it.msg), lead='';
    // 交接那一則(agent_report._show)第一行是「網站 要你本人處理，卡住 N 件：」:網站與件數放進小字那一行,標題直接是要做的事
    var hm=/^handoff:/.test(String(it.key||''))&&/^(\S+) 要你本人處理(?:，([^：\n]*))?：\n/.exec(msg);
    if(hm){lead=[hm[1],hm[2]].filter(Boolean).join(' · '); msg=msg.slice(hm[0].length).trim();}
    var chars=Array.from(msg), preview=chars.length>120?chars.slice(0,119).join('')+'…':msg;
    var go=/^https?:\/\//.test(String(it.url||''))?it.url:'';   // 後台一律附好(board_doc.page_of)
    var host=''; try{if(go)host=new URL(go).hostname;}catch(_e){}
    // 收著時摘要最多 120 字;打開後全文放在開合的內容裡(標題列不能選字、點一下就收起來),摘要用 CSS 讓位,同一段字只看得到一份。分組時來源寫在組名,不再每則寫一次
    var full='<div class="ib-full">'+esc(msg)+'</div>';
    var doIt=!!(it.need&&!it.done&&todo);
    var meta=[grouped?'':ibSrc(it),lead,j?companyOf(j):'',when].filter(Boolean).join(' · ');
    var head='<span class="ans-hmain"><span class="ans-hq"><span class="ib-msg">'+esc(preview)+'</span></span>'+
        (doIt?'<span class="ib-do">'+esc(ibText(it.need))+'</span>':'')+
        '<span class="ib-metarow"><span class="ib-meta">'+esc(meta)+'</span>'+(it.n>1?'<span class="ans-use">×'+it.n+'</span>':'')+'</span>'+
        '<span class="ib-links">'+
        (go&&!it.done?'<a class="ap-shot'+(nv?' ib-sub':'')+'" href="'+escA(go)+'" target="_blank" rel="noopener">打開'+(host?' '+esc(host):nv?'那一頁':'要處理的那一頁')+' ↗</a>':'')+
        (it.ev?evLink(it.ev.u||it.job,it.ev.f||it.ev,'那一頁的截圖'):it.noev&&!nv?'<span class="ans-use">'+esc(it.noev)+'</span>':'')+
        '</span></span>';
    var goto=j?'<div class="ib-job">'+jdTitleHTML(j)+'<button class="ap-undo" type="button" data-inboxgo="'+escA(it.job)+'">去看那張卡</button></div>'
        :(!inboxHere(it)?'<div class="ib-job"><button class="ap-undo" type="button" data-inboxtab="'+escA(inboxTab(it))+'">去「'+esc(tabLabel(inboxTab(it)==='discover'?'none':inboxTab(it)))+'」</button></div>':'');
    // 沒附截圖仍保留來源與處理入口;點開單則才看完整回報
    if(nv)return '<div class="ibrow ib-nv" data-ib="'+id+'">'+
      fold('ibv:'+it.id,head,'<div class="ans-body">'+full+
        (it.need?'<p class="ib-said">'+esc(AGENT)+' 說:'+esc(ibText(it.need))+'</p>':'')+goto+'</div>',{cls:'ib-nv-detail'})+
      '<div class="ans-acts">'+ibRerunHTML(it)+
        '<button class="ap-undo" type="button" data-inboxdone="'+id+'">處理好了</button></div></div>';
    // 還沒處理的「你要做的」標題列已經寫了,展開不再寫一次;處理好的標題不寫,展開才看得到。
    var body='<div class="ans-body">'+full+(it.need&&it.done?'<p class="ib-need">你要做的:'+esc(ibText(it.need))+'</p>':'')+
      (it.done?'<div class="ans-meta">'+(it.res?esc(mdOf(it.done))+' 自動收掉:'+esc(it.res):'你 '+esc(mdOf(it.done))+' 處理好了')+'</div>':'')+goto+
      (it.info?'':'<div class="ans-acts"><button class="'+(it.done?'ap-undo':'fm-go')+'" type="button" data-inboxdone="'+id+'">'+
        (it.done?'改回還沒處理':'處理好了')+'</button></div>')+'</div>';
    return fold('ib:'+it.id,head,body,{cls:'ansrow ibrow'+(it.done||it.info?'':' pend'),attr:' data-ib="'+id+'"'});
  }
  // 要他去哪一頁處理:回報附的那一頁(後台 board_doc.page_of 補上的),舊回報沒附就是那張卡的職缺頁;只給 http 開頭的
  function inboxTab(it){
    if(it.job){var f=FB[it.job]||{}; return f.app||'discover';}
    return (IB_FROM[it.from]||[])[1]||'';
  }
  function inboxHere(it){var t=inboxTab(it); return !t||(t==='discover'?DISCOVER.indexOf(active)>=0:t===active);}
  // 處理好的就清掉:不留「已處理」那一疊,沒有待處理的整塊不出現。
  // 卡已經移除的不算要你處理(卡上的原因也看不到了);放回看板就又列出來
  function inboxOpen(){return inboxList().filter(function(x){return !x.done&&!(x.job&&removed(x.job));});}
  // 照擋住投遞的程度排:要你做的(跟這一頁有關的、有卡的在前),再來是結果;同一級新的在前
  function inboxRank(x){var j=x.job&&jobOf(x.job); return (inboxTodo(x)?4:0)+(inboxHere(x)?2:0)+(j&&(FB[x.job]||{}).app==='ship'?1:0);}
  function inboxSorted(list){return list.slice().sort(function(a,b){return (inboxRank(b)-inboxRank(a))||String(b.at).localeCompare(String(a.at));});}
  function inboxPanelHTML(){
    // 每一頁都列全部要你處理的:以前只列跟這一頁有關的,代投的問題要先點到「可以投了」才看得到。
    // 要你做的排最前面、左邊一條警示色;沒附截圖的收進最後一個子開合(淡字,標題寫原因),不跟要你做的混在一起
    var open=inboxSorted(inboxOpen());
    if(!open.length)return '';
    var todos=open.filter(inboxTodo), nv=open.filter(function(x){return !x.info&&!inboxTodo(x);});
    var results=open.filter(function(x){return x.info&&!inboxTodo(x);});
    // 首頁「要你處理」那一列已經寫了回報幾件:這裡不再重複那個數字
    var dup=active==='none'&&todos.length;   // 跟 waitHTML 同一個條件
    return fold('inbox',AGENT+' 回報'+'<span class="fl-sum">'+[todos.length&&!dup?'<b>'+todos.length+' 件要你做</b>':'',results.length?results.length+' 則結果':'',nv.length?nv.length+' 件沒附截圖':''].filter(Boolean).join(' · ')+'</span>',
      (todos.length?'<div class="cuts">'+todos.map(function(x){return inboxRowHTML(x,false);}).join('')+'</div>':'')+
      inboxGroupsHTML(results)+
      (nv.length?fold('ib:noev','沒附截圖,先別照做 <span class="n">'+nv.length+'</span>',
        '<p class="cfg-help">程式自己沒截到那一頁,只是 '+esc(AGENT)+' 說的,不算要你處理。</p><div class="cuts">'+nv.map(function(x){return inboxRowHTML(x,false);}).join('')+'</div>',{cls:'ib-noev'}):''),
      {cls:'cuts-d inbox-d',hcls:'cuts-sum'});
  }
  // 結果才照來源分組並分批展開;要你做的在上面全部露出。
  // 回報一多(重度使用,上百則)整片攤開會把職缺推到十幾個螢幕外;只有一則的來源併成「其他」,不為一則開一組
  var IB_PEEK=3;
  function inboxGroupsHTML(list){
    var n=Object.create(null), by=Object.create(null), order=[], OTHER='\u0000其他';
    list.forEach(function(it){var s=ibSrc(it); n[s]=(n[s]||0)+1;});
    // list 已照急迫排好:組第一次出現的位置就是組裡最急那則的位置,「其他」也一樣
    list.forEach(function(it){var k=n[ibSrc(it)]>1?ibSrc(it):OTHER; if(!by[k]){by[k]=[]; order.push(k);} by[k].push(it);});
    var one=order.length<2;
    return order.map(function(k){var it=by[k], row=function(x){return inboxRowHTML(x,!one&&k!==OTHER);};   // 「其他」裡來源各不同,每則照寫來源
      var name=k===OTHER?'其他':k;
      return '<div class="ib-grp">'+(one?'':'<div class="ib-gh">'+esc(name)+' <span class="n">'+it.length+'</span></div>')+
        '<div class="cuts">'+it.slice(0,IB_PEEK).map(row).join('')+'</div>'+
        (it.length>IB_PEEK?fold(k===OTHER?'ibg:*':'ibg:'+k,'再看 '+(it.length-IB_PEEK)+' 則','<div class="cuts">'+it.slice(IB_PEEK).map(row).join('')+'</div>',{cls:'ib-more'}):'')+
        '</div>';}).join('');
  }
  function renderInbox(){var b=$('inboxbar'); if(b)b.innerHTML=inboxPanelHTML(); renderFillList();}
  // ---- 🚀 填表進度:「可以投了」的卡哪幾張填好、哪張正在填、哪幾張沒填成,放在每一頁最上面 ----
  // 以前要點進「可以投了」、一張一張看卡才知道填過沒有;填好的直接在這一行按 👀 看那一頁。
  // 資料直接看每張卡的填表紀錄(手動按的、自動流程填的都算),正在填的那張看伺服器帶回來的進度。
  // 預設收起來,只留一行摘要(要你處理的數字加粗;警示色只留給首頁「要你處理」那一列):攤開時三筆提醒就把清單擠到第一屏外面。點開才看逐筆。
  var FL_OPEN=false;
  function fillListHTML(){
    // 面試準備那一頁不放:那一頁在準備面試,這一列整片攤開,題目被擠到第一屏外面(2026-10-12 他:「我完全找不到題目在哪裡」)
    if(active==='iv')return '';
    var FL_WARN={unsure:1,wait:1,gone:1,bad:1};
    var rows={unsure:[],run:[],ok:[],redo:[],wait:[],gone:[],bad:[]}, todo=0, SS={}, ORDER=['unsure','run','ok','redo','wait','gone','bad'];
    var cnt={};
    // 放哪一格跟卡上同一個判斷(cardState);送出結果不明自己一格、排最前面
    onPage('ship').forEach(function(j){var S=cardState(j); if(S.locked)return; SS[j.id]=S;
      if(S.fill.kind==='todo'){todo++; return;} rows[S.fill.kind].push(j);
      cnt[S.fill.kind]=(cnt[S.fill.kind]||0)+1;});
    if(!ORDER.some(function(k){return rows[k].length;}))return '';
    function row(j,kind){var S=SS[j.id], id=escA(j.id), rs=S.runStage;
      var st=kind==='run'?ic('hourglass')+' 正在'+(rs==='submit'?'送出':rs==='fix'?'改':'填')+(APPLY.running&&applyNamed(j.id)?' · 已 '+minsOf(APPLY)+' 分鐘':''):icLead(S.fill.ic)+esc(S.fill.text);
      return '<div class="fl-row fl-'+kind+'"><button class="fl-name" type="button" data-fillgo="'+id+'">'+esc(cardName(j))+'</button>'+
        '<span class="fl-st">'+st+'</span>'+
        (S.eye?'<button class="ap-undo" type="button" data-livego="'+id+'">'+ic('eye')+' 看頁面</button>':'')+'</div>';}
    var n=function(k,t){var c=cnt[k]||0; return c?(FL_WARN[k]?'<b class="fl-n-warn">'+t+' '+c+'</b>':t+' '+c):'';};
    var head='填表進度<span class="fl-sum">'+[n('unsure','送出結果不明'),n('ok','填好'),n('run',APPLY.stage==='submit'?'正在送出':APPLY.stage==='fix'?'正在改':'正在填'),
      n('redo','會自動重做'),n('wait','填好但還有事'),n('gone','頁面不見'),n('bad','沒填成')].concat(todo?['還沒填 '+todo]:[]).filter(Boolean).join(' · ')+'</span>';
    return '<details class="fold cuts-d fl-d"'+(FL_OPEN?' open':'')+'><summary class="fold-h cuts-sum">'+head+'</summary><div class="cuts">'+
      ORDER.map(function(k){return rows[k].map(function(j){return row(j,k);}).join('');}).join('')+'</div></details>';
  }
  function renderFillList(){var b=$('filllistbar'); if(b)b.innerHTML=fillListHTML(); renderWait();}
  // ---- 首頁「要你處理」:散在各分頁、收起來的面板裡要他動手的事,一列看完,點了直接去 ----
  // 照擋住投遞的程度排:答案沒確認填不了表 → 可以投了卡住的 → agent 回報要你做的 → 待你決定的卡。
  // 首頁(新職缺)攤開成大數字格;其他分頁是同一條裡的一行開合,收著時填表進度、回報跟著收在它後面(board.css 的 .wait-d),打開才看到細節
  function waitHTML(){
    var na=ansTodo().length, ib=inboxOpen().filter(inboxTodo).length;
    var sh=onPage('ship').filter(function(j){var S=cardState(j); return !S.locked&&!S.busy&&S.todo;}).length;
    // 待你決定、準備履歷只列真的要他按的:自動推進、自動準備會接的、正在跑的不列
    var rd=FLOW.auto_advance?0:readyPassList().length, pw=PREP.running?0:prepWaiting().length;
    // [張數, 收成一行時的短名, 攤開的那一格]
    var it=[[na,'常用答案',wtCell(na,'常用答案待確認','data-ansq="1"')],
      [sh,'可以投了卡住',wtCell(sh,'可以投了卡住','data-gotab="ship"')],
      // 回報直接寫最急那件要做什麼、對誰;點了打開那一則。下面回報的標題就不再寫這個數字
      [ib,'回報',ib?inboxWaitHTML(ib):''],
      [rd,'待你決定',wtCell(rd,'待你決定可以送','data-gotab="ready"')],
      [pw,'準備履歷',wtCell(pw,'準備履歷還沒開始','data-gotab="prep"')]].filter(function(x){return x[0];});
    if(!it.length)return '';
    var grid='<div class="wt-grid">'+it.map(function(x){return x[2];}).join('')+'</div>';
    if(active!=='none')return fold('wait','要你處理<span class="fl-sum">'+(APPLY.running?'正在填表 · ':'')+it.map(function(x){return x[1]+' <b>'+x[0]+'</b>';}).join(' · ')+'</span>',
      grid,{cls:'cuts-d wait-d',hcls:'cuts-sum'});
    return '<div class="waitrow"><div class="wt-hd"><span class="wt-dot" aria-hidden="true"></span><span class="wt-k">要你處理</span></div>'+grid+'</div>';
  }
  // 一件一格:上面大數字(警示色),下面一行講是什麼;整格就是那顆鈕
  function wtCell(n,what,attr){return '<button class="wt-b" type="button" '+attr+'><b class="wt-n">'+n+'</b><span class="wt-l">'+what+'</span></button>';}
  // 最急那則「最急:完成 Cloudflare 安全驗證(104)」:你要做的取第一句,太長截掉;對象是那張卡的公司,沒有卡就是回報從哪來
  // 最急 = 擋住投遞的:可以投了那張卡的排最前,再來是有卡的,最後才是流程本身的(找缺、同步);同一級新的在前。不看是不是這一頁
  function inboxUrgency(x){var a=x.job&&jobOf(x.job)?(FB[x.job]||{}).app:''; return (a==='ship'?2:0)+(a?1:0);}
  function inboxWaitHTML(n){var it=inboxOpen().filter(inboxTodo).sort(function(a,b){return (inboxUrgency(b)-inboxUrgency(a))||String(b.at).localeCompare(String(a.at));})[0], j=it.job&&jobOf(it.job);
    var need=ibText(it.need||it.msg).split(/[;；。\n]/)[0].trim(); if(need.length>26)need=need.slice(0,25)+'…';
    var who=j?companyOf(j):((/^\S+\.(?:com|tw|io|org|net)\S*/.exec(it.msg||'')||[])[0]||(IB_FROM[it.from]||[])[0]||'');
    // 大數字是要你做的回報幾則,字先講這個;最急那則另起一行,不然 52 跟一則的內容並排,看起來像那件事有 52 個
    return wtCell(n,'則回報要你做<span class="wt-sub">最急：'+esc(need)+(who?'（'+esc(who)+'）':'')+'</span>','data-openinbox="'+escA(it.id)+'"');}
  // 首頁自己一個框,放在填表進度、回報、找新職缺那一排(#topbars)上面;其他分頁是那一排的第一格
  function renderWait(){var tb=$('topbars'); if(!tb)return; var w=$('waitbar');
    if(!w){w=document.createElement('div'); w.id='waitbar';}
    var home=active==='none'; if(!w.parentNode||(w.parentNode===tb)===home)(home?tb.parentNode:tb).insertBefore(w,home?tb:tb.firstChild);
    w.innerHTML=waitHTML();}
  document.addEventListener('click',function(e){var b=e.target.closest&&e.target.closest('[data-openinbox]'); if(!b)return;
    var d=document.querySelector('#inboxbar details.inbox-d'); if(!d)return;
    d.open=true; var r=document.querySelector('#inboxbar [data-ib="'+CSS.escape(b.getAttribute('data-openinbox'))+'"]');
    if(r&&r.tagName==='DETAILS')r.open=true;
    // 捲到回報那一塊的標題;那一則在畫面外才再往下捲到它
    d.scrollIntoView({block:'start'}); if(r&&r.getBoundingClientRect().bottom>window.innerHeight)r.scrollIntoView({block:'nearest'});});
  // 每頁才有的幾條(回報、找新職缺、你的履歷)放在分頁籤「下面」:放上面的話,切頁時它們一出一沒,
  // 分頁籤整排跟著上下跳,手指/滑鼠剛好點不到下一顆。
  // 這幾條收在同一個容器(#topbars)裡,一條一列:樣子見 board.css 的 #topbars。
  (function(){var fb=document.createElement('div'); fb.id='findbar';
    var tb=document.createElement('div'); tb.id='topbars'; tb.appendChild(fb);
    var t=$('app'); if(t&&t.parentNode)t.parentNode.insertBefore(tb,t);
    fb.addEventListener('input',function(e){if(e.target.id==='find-dir')findDraft=e.target.value;});
    fb.addEventListener('click',function(e){
      var mu=e.target.closest('[data-fmute]');
      if(mu){var dir=mu.getAttribute('data-fmute');
        function flip(){FB['__research__']=FB['__research__']||{};
          var m=(FB['__research__'].mute||[]).slice(), i=m.indexOf(dir);
          if(i>=0)m.splice(i,1); else m.push(dir);
          FB['__research__'].mute=m; dirty['__research__']=true; refreshBar(); scheduleSave(900);
          var fr=$('find-rounds'); if(fr)fr.innerHTML=findRoundsHTML(); return i<0;}
        var on=flip();
        snack(on?'已記下:下一輪別再往「'+dir+'」找':'已改回:這個方向可以再找',flip);
        return;}
      var b=e.target.closest('[data-find]'); if(!b||b.disabled)return;
      var m=b.getAttribute('data-find'), body={mode:m};
      if(m==='dir'){body.text=(findDraft||'').trim();
        if(!body.text){var ta=$('find-dir'); if(ta)ta.focus(); snack('先寫一句要往哪個方向挖'); return;}}
      if(m==='seed'){var sl=seedList();
        if(!sl.length){snack('還沒指名要找什麼'); return;}
        body.seeds=sl.map(function(x){return {k:x.k,v:x.v};});
        // 送出去就清掉清單:這一輪已經帶走了,留著他會不知道跑過沒有(要再找就再點一次)
        FB['__seeds__']=[]; dirty['__seeds__']=true; renderFind(); renderAll(); refreshBar(); scheduleSave(900);}
      body.limit=runN('research');
      // 格子的值直接帶上:填完馬上按,存設定那一個請求可能還沒到,不能只靠伺服器讀設定
      var fm=document.querySelector('#findrow input[data-findmin]');
      if(fm){var fv=String(fm.value).trim(); body.minutes=fv===''?0:Number(fv);}
      var ft=readFindTerms(); if(!ft)return;   // 條件有一格不合理:先改好再找
      body.terms=ft;
      startRun('research',body,b);});
    renderFind();
  })();
  (function(){var cb=document.createElement('div'); cb.id='cutbar'; $('topbars').appendChild(cb);})();
  (function(){var fl=document.createElement('div'); fl.id='filllistbar';
    var t=$('findbar')||$('app'); if(t&&t.parentNode)t.parentNode.insertBefore(fl,t);
    fl.addEventListener('toggle',function(e){if(e.target.classList&&e.target.classList.contains('fl-d'))FL_OPEN=e.target.open;},true);
    fl.addEventListener('click',function(e){var g=e.target.closest('[data-fillgo]'); if(g)goToJob(g.getAttribute('data-fillgo'),'ship');});
  })();
  (function(){var ib=document.createElement('div'); ib.id='inboxbar';
    var t=$('findbar')||$('app'); if(t&&t.parentNode)t.parentNode.insertBefore(ib,t);
    ib.addEventListener('click',function(e){
      var d=e.target.closest('[data-inboxdone]');
      if(d){var id=d.getAttribute('data-inboxdone'), it=inboxList().filter(function(x){return x.id===id;})[0]; if(!it)return;
        // 他親手按的:記到幾點幾分(後台 next_step.handed 拿它跟最後一次填表比);之前程式自動收掉的原因(res)清掉
        if(it.done){delete it.done; delete it.done_at; delete it.res;}
        else{var n=new Date(); it.done=today(); it.done_at=new Date(n-n.getTimezoneOffset()*6e4).toISOString().slice(0,19); delete it.res;}
        edit(['__inbox__'],it.done?'標成處理好了':'改回還沒處理');
        return;}
      var rr=e.target.closest('[data-ibrerun]');
      if(rr){var p=rr.getAttribute('data-ibrerun').split('|');
        if(p[0]==='sync')cfgStartSync();
        else startRun(p[0],p[1]?(p[0]==='apply'?{stage:'fill',url:p[1]}:{url:p[1]}):{limit:runN(p[0])},rr);
        return;}
      var gt=e.target.closest('[data-inboxtab]');
      if(gt){var tk=gt.getAttribute('data-inboxtab'); switchTab(tk==='discover'?'none':tk); return;}
      var g=e.target.closest('[data-inboxgo]');
      if(g){var gid=g.getAttribute('data-inboxgo'); goToJob(gid,placeOf(gid)||'none');}
    });
    renderInbox();})();
  // ---- ⚙ 設定:使用者只碰網頁就能把 jobsalvo 設定好(履歷、硬規則、填表做法、分類、agent、ego) ----
  // 資料在伺服器的 /api/settings;這裡改的是一份工作副本(CFGW 設定、CFGT 三份文字),按「💾 儲存設定」才寫回。
  // 上傳檔案例外:檔一傳上去就連同設定一起存,不用再按儲存(不然使用者以為傳好了,其實沒記進設定)。
  var CFGD=null, CFGW=null, CFGT=null, CFGDIRTY=false, CFGAWAY=false, CFG0='', CFGWNOTE=null, CFGWNOTE_LOADING=false, CFGWNOTE_ERROR='';
  // 同步:設定頁的「全部同步」、每份的「同步這份履歷」和回報裡「沒附截圖」那幾則的重跑入口共用;
  // 帶 platform、lang、variant 只同步那一份,不帶就是全部同步。設定有沒存的改動就先存
  function cfgStartSync(args){
    args=args&&typeof args==='object'?args:{};
    var label=args.platform&&args.lang&&args.variant?'這份平台履歷同步':'全部同步';
    var go=function(){fetch('/api/run/sync',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(args)})
      .then(function(r){return r.json().then(function(d){if(!r.ok)throw Error(d.msg||'同步沒開始'); return d;});})
      .then(function(d){MISC.sync=d; renderCfg(); snack(label+'已在背景開始'); setTimeout(syncFromServer,1000);})
      .catch(function(err){snack(label+'沒開始：'+err.message);});};
    if(CFGDIRTY)cfgSave(false).then(go).catch(function(err){snack('設定沒存成：'+err.message+'。改好設定後再按「'+label+'」');}); else go();}
  // 有沒有改動 = 工作副本跟讀進來(或剛存好)那一刻比:改了又改回去、刪掉再按復原,都算沒有改動
  function cfgSnap(){return JSON.stringify([CFGW,CFGT]);}
  function _clone(o){return JSON.parse(JSON.stringify(o===undefined?null:o));}
  function cfgLoad(cb){
    fetch('/api/settings').then(function(r){return r.json();}).then(function(d){
      LANGBEHIND=d.lang_behind||{};
      // 還有沒存的改動(例:等分類建議時在打字、開關開機啟動):只換伺服器那邊的狀態(環境檢查、檔案、建議…),
      // 他的工作副本和它根據的那一版留著。以前整份換掉,打到一半的字就沒了;存的時候版本對不上會擋下來,不會蓋掉別處的改動
      if(CFGDIRTY&&CFGD){['settings','effective','texts','version','conflict'].forEach(function(k){d[k]=CFGD[k];}); CFGD=d; return;}
      // 從「實際生效的值」起頭(他看到的就是現在在用的,包括預設);存的時候只送他改過的欄(cfgSave)
      CFGD=d; CFGW=_clone(d.effective); CFGT=_clone(d.texts||{}); CFGDIRTY=false; CFG0=cfgSnap(); refreshBar();
    }).then(function(){cb&&cb();},function(){$('app').innerHTML='<div class="emptytab">讀不到設定(伺服器沒回應)</div>';});
  }
  function cfgGet(path,o){o=o||CFGW;path.split('.').forEach(function(k){o=(o==null)?undefined:o[k];});return o;}
  function cfgSet(path,v){var ks=path.split('.'),o=CFGW;
    ks.slice(0,-1).forEach(function(k){if(o[k]==null||typeof o[k]!=='object')o[k]={}; o=o[k];}); o[ks[ks.length-1]]=v; CFGDIRTY=true;}
  function langName(l){return langLabel(l);}
  function fileName(p){return p?String(p).split('/').pop():'';}
  // 打開設定頁的某一段並捲過去;從別頁過來時設定還在讀,讀好才捲得到。
  function cfgGo(g){
    FOLD[g]=1;
    if(active!=='cfg')switchTab('cfg'); else renderCfg();
    var n=0;(function go(){var d=document.querySelector('[data-fold="'+g+'"]');
      if(d)d.scrollIntoView({block:'start'}); else if(n++<40)setTimeout(go,100);})();
  }
  document.addEventListener('click',function(e){var b=e.target.closest&&e.target.closest('[data-gocfg]');
    if(b)cfgGo(b.getAttribute('data-gocfg'));});
  document.addEventListener('click',function(e){var b=e.target.closest&&e.target.closest('[data-cfjump]'); if(!b)return;
    var h=$('cfg-g-'+b.getAttribute('data-cfjump')); if(h)h.scrollIntoView({block:'start'});});
  function cfgChecklist(){
    var resumes=cfgGet('resume.resumes')||[];
    var available=CFGD.files||[];
    var hasFile=resumes.some(function(x){return x.enabled!==false&&(CFGW.resume.langs||[]).some(function(l){var p=(x.files||{})[l];return p&&available.indexOf(p)>=0;});});
    var br=cfgBrowserRuntime(), chromeOk=!!(br&&CFGD.ego&&CFGD.ego.ok);
    // 幫你填表能不能用:清單收成一行時也要看得到(只寫「1/1 完成」,他到投遞才發現填表跑不起來)。
    // 用環境檢查實際連 ego 的那一項(doctor 的 ego);沒跑到那一項就用設定頁讀到的 ego 狀態
    var dg=((CFGD.doctor||{}).checks||[]).filter(function(x){return x.key==='ego';})[0];
    var fillOk=chromeOk&&(!dg||dg.ok), fillWhy=!br?'還沒有勾「用它操作 ego」的 agent':dg&&!dg.ok?dg.detail:((CFGD.ego||{}).reason||'');
    var fillSt=hasFile?'<button class="cfg-fill'+(fillOk?' ok':'')+'" type="button" data-cfgo="cfg:agent" title="'+escA(fillWhy)+'">'+
      ic(fillOk?'circle-check':'triangle-alert')+' 幫你填表:'+(fillOk?'可以用':'還不能用(選用) '+ic('arrow-right'))+'</button>':'';
    return '<div class="cfg-check'+(hasFile?' done':'')+'"><div class="cfg-ch-h">'+ic('list-checks')+' 開始前 '+(hasFile?'1/1 '+ic('check'):'0/1')+fillSt+'</div>'+
      '<button class="cfg-ch'+(hasFile?' ok':'')+'" type="button" data-cfgo="cfg:resumes">'+
      (hasFile?ic('circle-check')+' ':ic('circle')+' ')+'上傳至少一份履歷('+ic('file-text')+' 你的履歷)</button>'+
      '<button class="cfg-ch'+(chromeOk?' ok':'')+'" type="button" data-cfgo="cfg:agent">'+
      (chromeOk?ic('circle-check')+' ':ic('circle')+' ')+'(選用)要幫你填表:準備 ego('+ic('bot')+' Agent 與瀏覽器)</button></div>';
  }
  // 勾了「用它操作 ego」的那一個 agent 是哪一種;沒有回 ''(只准勾一個)
  function cfgBrowserRuntime(){
    var a=((CFGW.agent||{}).agents||[]).filter(function(x){return x.browser&&x.runtime!=='command-code';})[0];
    return a?(a.runtime==='claude-code'?'claude-code':'codex'):'';
  }
  function cfgDoctorRow(x){
    var mark=x.ok?ic('circle-check')+' ':x.required===false&&!x.warn?ic('info')+' ':ic('triangle-alert')+' ', act=x.action||{};
    return '<div class="cfg-row"><span class="cfg-file">'+mark+esc(x.label)+'｜'+esc(x.detail||'')+
      (x.fix?'<br>處理方式：'+esc(x.fix):'')+'</span>'+
      (act.use_runtime?'<button class="cfg-b" type="button" data-cfuseagent="'+escA(act.use_runtime)+'">'+esc(act.label||'改用')+'</button>':'')+'</div>';
  }
  function cfgDoctorHTML(){
    var d=CFGD.doctor||{}, checks=d.checks||[], optionalMissing=checks.some(function(x){return x.required===false&&!x.ok;});
    // warn:不擋找缺、但他該知道的(資料夾沒在存版、舊資料沒轉):跟必要的一樣攤開,不收進「部分功能未設定」
    var warned=checks.some(function(x){return x.warn&&!x.ok;});
    var summary=d.ok?(warned?'找缺可用；有要處理的提醒':optionalMissing?'找缺可用；部分功能未設定':'通過'):'需要處理';
    var rows=checks.map(cfgDoctorRow).join('');
    // 必要的都過就收成一行(選用的沒設定由上面「開始前」清單帶他去做,這裡不重講一遍);必要的有缺才攤開,只列要處理的
    if(d.ok&&!warned)return fold('cfg:doctor','環境檢查:'+summary+' <span class="n">'+checks.length+' 項</span>',rows,{cls:'cfg-d cfg-doc'});
    var bad=checks.filter(function(x){return !x.ok;}), good=checks.filter(function(x){return x.ok;});
    return '<div class="cfg-check"><div class="cfg-ch-h">'+ic('stethoscope')+' 環境檢查：'+summary+'</div>'+bad.map(cfgDoctorRow).join('')+
      (good.length?fold('cfg:doctor-ok','其他 '+good.length+' 項通過',good.map(cfgDoctorRow).join(''),{cls:'cfg-d'}):'')+'</div>';
  }
  function cfgHistoryHTML(){      // 放在「⚙ 其他」:第一次用的人用不到,不佔設定頁最上面
    var h=CFGD.git_history||{};
    return '<div class="cfg-row"><label class="cfg-k">版本紀錄</label><span class="cfg-file">'+
      (h.fix||h.conversion?ic('triangle-alert')+' ':'')+esc(h.message||'尚無版本紀錄')+(h.pending?'｜正在記錄':'')+
      (h.conversion?'<br>'+esc(h.conversion):'')+(h.fix?'<br>處理方式：'+esc(h.fix):'')+'</span></div>';
  }
  // 「⚙ 其他」的版本那一列:跟遠端 main(tools/update.py);切在別的分支、有沒提交變更的只說原因,不給按鈕。
  // 有新版就在標題「求職儀表板」旁邊出現一個小小的「⬆ 更新」(手機只留箭頭),按了就更新。
  // 以前只在設定頁最底下「版本」那一列,沒人會去看;做成大按鈕又太搶眼。
  // 不能從這裡更新的(切在別的分支、有沒提交的改動)也亮,按了帶去設定頁看原因。
  (function(){var tt=document.querySelector('#hdr .topttl'); if(!tt)return;
    var b=document.createElement('button'); b.type='button'; b.id='updchip'; b.className='upd-chip'; b.hidden=true;
    tt.appendChild(b);
    function fill(){fetch('/api/update').then(function(r){return r.json();}).then(function(u){
      if(!u.new){b.hidden=true; return;}
      b.hidden=false; b.disabled=false; b.blocked=!!(u.blocked||u.busy);
      b.innerHTML=ic('circle-arrow-up')+'<span class="upd-txt"> 更新</span>';
      b.title=(u.blocked||u.busy)?('有新版,但'+(u.busy||u.blocked)):('有新版,按了更新到 '+(u.latest||'最新版'));
      b.setAttribute('aria-label',b.title);}).catch(function(){});}
    b.addEventListener('click',function(){
      if(b.blocked){cfgGo('cfg:sys'); return;}
      b.disabled=true; b.innerHTML=ic('circle-arrow-up')+'<span class="upd-txt"> 更新中…</span>';
      doUpdate(function(ok){fill(); if(ok)cfgUpdateFill();});});
    window.__updFill=fill;   // 設定頁「現在檢查」查完順便更新這顆
    fill(); setInterval(fill,3600*1000);   // 伺服器那邊每小時最多問一次遠端,這裡跟著一小時看一次
  })();
  // now:按了「現在檢查」,不等每小時那一次,當場去問
  function cfgUpdateFill(now){var row=$('cfg-update'); if(!row)return;
    fetch(now?'/api/update/check':'/api/update',now?{method:'POST'}:undefined).then(function(r){return r.json();}).then(function(u){
      if(now&&window.__updFill)window.__updFill();
      var cur=u.current||'讀不到', t;
      if(u.latest===null)t=esc(cur)+' · 查不到最新版(沒網路?)';
      else if(!u.new)t=esc(cur)+(u.latest?' · 已經是最新'+(u.checked?'('+new Date(u.checked*1000).toTimeString().slice(0,5)+' 查的)':''):'');
      else t=esc(cur)+' → 有新版 <b>'+esc(u.latest)+'</b>';
      var auto=CFGW&&CFGW.updates&&CFGW.updates.auto!==false;
      var checked=u.auto_status||{}, last=checked.at?'<br>上次更新：'+esc(new Date(checked.at*1000).toLocaleString())+' · '+esc(checked.version||'')+(checked.msg?' · '+esc(checked.msg):''):'',
        failure=checked.failure?'<br>最近一次更新失敗：'+esc(new Date(checked.failure.at*1000).toLocaleString())+' · '+esc(checked.failure.msg||''):'';
      var autoRow='<label class="cfg-file"><input type="checkbox" data-cfb="updates.auto"'+(auto?' checked':'')+'> 自動更新(開機自動啟動時每小時檢查)</label>';
      var btn=u.new&&!u.blocked&&!u.busy?'<button class="cfg-b" type="button" data-cfupdate="1">更新到 '+esc(u.latest)+'</button>':'';
      row.innerHTML='<label class="cfg-k">版本</label><span class="cfg-file">'+t+(u.blocked?'<br>'+esc(u.blocked):'')+'</span>'+btn+
        (u.busy?'<br>'+esc(u.busy):'')+(u.automatic_blocked?'<br>'+esc(u.automatic_blocked):'')+last+failure+autoRow+
        (u.new?'':'<button class="cfg-b" type="button" data-cfupcheck="1">'+ic('refresh-cw')+' 現在檢查</button>');
    }).catch(function(){row.querySelector('.cfg-file').textContent='查不到版本';});}
  document.addEventListener('click',function(e){var c=e.target.closest&&e.target.closest('[data-cfupcheck]'); if(!c)return;
    c.disabled=true; c.textContent='檢查中…'; cfgUpdateFill(true);});
  document.addEventListener('click',function(e){var b=e.target.closest&&e.target.closest('[data-cfupdate]'); if(!b)return;
    b.disabled=true; b.textContent='更新中…';
    doUpdate(function(){cfgUpdateFill();});});
  // 按了更新:問後台更新、講結果;after(ok) 收尾(成功才是 true)
  function doUpdate(after){fetch('/api/update',{method:'POST'}).then(function(r){return r.json();}).then(function(d){
    snack(d.msg||(d.ok?'更新好了':'沒更新成功')); after(true);}).catch(function(){snack('沒更新成功'); after(false);});}
  // base:這份在設定裡的位置(resume.resumes.N);每個語言多一格「送出檔名」:公司申請頁上看到的檔名,他自己取
  function cfgLangFileRows(kind,id,files,styles,base,names){
    var langs=CFGW.resume.langs||[];
    return langs.map(function(l){var f=(files||{})[l], which=kind+'|'+id+'|'+l;
      var preview=f&&/\.(pdf|md|markdown)$/i.test(f)?'<button class="cfg-b" type="button" data-srcpv="'+escA('/api/source-preview?kind='+
        encodeURIComponent(kind)+'&id='+encodeURIComponent(id)+'&lang='+encodeURIComponent(l))+'">'+ic('eye')+' 預覽</button>':'';
      // 設定裡記著檔名、檔案卻不在資料夾裡(被搬走或刪掉):講出來,不然看起來像是好的
      var gone=f&&(CFGD.files||[]).indexOf(f)<0;
      var markdown=f&&/\.(md|markdown)$/i.test(f), style=(styles||{})[l], warning=(CFGD.render_warnings||[]).find(function(w){
        return w.kind===kind&&w.id===id&&w.lang===l;});
      var styleRow=markdown?'<div class="cfg-row"><label class="cfg-k">PDF 樣式</label><span class="cfg-file">'+
        (style?ic('palette')+' '+esc(fileName(style)):'<i>未指定，使用瀏覽器原生排版</i>')+'</span><label class="cfg-b">'+
        (style?'換樣式':'上傳 CSS')+'<input type="file" accept=".css,text/css" data-cfstyle="'+escA(which)+'" hidden></label></div>':'';
      var pageWarning=warning?'<div class="cfg-row"><span class="cfg-file">'+ic('triangle-alert')+' '+esc(fileName(f))+' 排成 '+warning.pages+' 頁；建議檢查版面。</span></div>':'';
      return '<div class="cfg-row"><label class="cfg-k">'+esc(langName(l))+'版</label><span class="cfg-file'+(gone?' gone':'')+'">'+(f?(gone?ic('triangle-alert')+' 找不到檔案:':ic('file-text')+' ')+esc(fileName(f)):'<i>還沒上傳</i>')+'</span>'+
        (gone?'':preview)+'<label class="cfg-b">'+(f&&!gone?'換一份':(gone?'重新上傳':'上傳'))+'<input type="file" data-cfup="'+escA(which)+'" hidden></label></div>'+(kind==='resume'?langBehindHTML(id,l):'')+styleRow+pageWarning+
        (base?'<div class="cfg-row"><label class="cfg-k">'+esc(langName(l))+'版送出檔名</label><input class="cfg-in" data-cf="'+escA(base+'.send_names.'+l)+'" value="'+escA((names||{})[l]||'')+'" placeholder="空白就用上傳的檔名'+(f?':'+escA(fileName(f).replace(/\.(md|markdown)$/i,'.pdf')):'')+'"></div>':'');}).join('');
  }
  // 平台履歷卡住、要你處理的:這一次全部同步沒過的,加上回報裡還卡著這一份的要你做(交接成立,或連續幾輪沒做完)。一份平台履歷 = 平台|語言|履歷
  function cfgSyncKey(p,l,v){return p+'|'+l+'|'+v;}
  // states:狀態已跟上(ok)的那一份不看上一輪的失敗結果(之後被別的流程同步成功就是這樣)
  function cfgSyncStuck(states){var progress=MISC.sync||{}, out={}, done={};
    (states||[]).forEach(function(r){if(r.state==='ok')done[cfgSyncKey(r.platform,r.lang,r.variant)]=1;});
    (progress.results||[]).forEach(function(x){var k=cfgSyncKey(x.platform,x.lang,x.variant); if(!x.ok&&!done[k])out[k]={msg:x.msg||'請看回報',who:x.platform};});
    // 回報記著卡住的是哪幾件(agent_report.settle 的 parts:'sync:平台/語言/履歷')
    inboxOpen().filter(inboxTodo).forEach(function(x){Object.keys(x.parts||{}).forEach(function(s){
      var m=/^sync:(.+)\/([^\/]+)\/([^\/]+)$/.exec(s); if(!m)return;
      var k=cfgSyncKey(m[1],m[2],m[3]); if(!out[k]||!out[k].ib)out[k]={msg:ibText(x.need||'看回報'),ib:x.id,who:m[1]};});});
    return out;}
  function cfgStuckHTML(x){return '<div class="cfg-help">卡住：'+esc(x.msg)+(x.ib?' <button class="cfg-b" type="button" data-openinbox="'+escA(x.ib)+'">看回報</button>':'')+'</div>';}
  function cfgSyncHTML(part){
    var progress=MISC.sync||{}, states=CFGD.profile_status||[], stuck=cfgSyncStuck(states);
    var label={ok:'已跟上最新原稿','master-changed':'落後',unchecked:'還沒同步'};
    function shot(round,file,title){
      if(!round||!file||!/\.(png|jpe?g)$/i.test(file))return '';
      var src='/api/evidence-file?c=&r='+encodeURIComponent(round)+'&f='+encodeURIComponent(file);
      return '<figure class="cfg-sync-shot"><figcaption>'+esc(title)+'</figcaption><a href="'+escA(src)+'" target="_blank" rel="noopener" title="看整張"><img loading="lazy" src="'+escA(src)+'" alt="'+escA(title)+'"></a></figure>';
    }
    // 沒字不等於沒讀到(next_step._change_text 同一條)
    function changeText(c,side){return c[side+'_text']||(!c.reason?'（沒有文字）':c[side+'_status']==='readable'?'（這筆沒列文字）':'（沒有讀到）');}
    function changeHTML(round,item,c,meta,index,pageKey){
      var select=c.restorable&&c.change_id?'<label class="cfg-sync-select"><input type="checkbox" data-cfsync-change="'+
        escA(JSON.stringify(meta))+'" value="'+escA(c.change_id)+'"> 選取恢復</label>':'';
      var detail=fold(['cfg-sync-change',round,meta.platform,meta.lang,meta.variant,meta.version,pageKey,index].join(':'),
        esc(item||'頁面變動')+' · '+esc((c.verdicts||[]).join('、')),
        '<div class="cfg-sync-pair"><div><b>改前</b><pre>'+esc(changeText(c,'before'))+'</pre></div>'+
        '<div><b>改後</b><pre>'+esc(changeText(c,'after'))+'</pre></div></div>'+
        '<div class="cfg-sync-shots">'+shot(round,c.before_shot,'改前截圖')+shot(round,c.after_shot,'改後截圖')+'</div>',
        {hcls:'cfg-sync-title'});
      return '<div class="cfg-sync-change">'+select+detail+'</div>';
    }
    function visualHTML(v,r,review){
      var changes=Array.isArray(v.page_changes)?v.page_changes:[], pages=Array.isArray(v.pages_compared)?v.pages_compared.slice():[];
      var visibleChangeCount=changes.filter(function(c){
        return !!c.change_id||(!c.reason&&(c.before_text||c.after_text));
      }).length;
      if(!pages.length){
        var seen={}; changes.forEach(function(c){var key=String(c.page_tab_id||c.page_url||'');
          if(key&&!seen[key]){seen[key]=1;pages.push({page_tab_id:key,page_url:c.page_url||''});}});
      }
      var defaultTab=pages.length?String(pages[0].page_tab_id||pages[0].page_url||''):'';
      var grouped={}; changes.forEach(function(c){var key=String(c.page_tab_id||c.page_url||defaultTab); (grouped[key]||(grouped[key]=[])).push(c);});
      var intended=(Array.isArray(v.intended_changes)?v.intended_changes:[]).map(function(x){
        var fact=('before_read' in x||'after_read' in x)?
          '改前讀得到：'+(x.before_read?'是':'否')+'；改後讀得到：'+(x.after_read?'是':'否'):
          (x.marker||'沒比到');
        return '<div class="cfg-sync-intent"><b>'+esc(x.item||v.item||'本機原稿')+'</b>'+
          '<div class="cfg-help">'+esc(fact)+'</div><div class="cfg-sync-pair">'+
          '<div><b>改前</b><pre>'+esc(x.before||'（沒有原文）')+'</pre></div>'+
          '<div><b>改後</b><pre>'+esc(x.after||'（沒有新原文）')+'</pre></div></div></div>';
      }).join('');
      var captureStatus=v.capture_status||{}, captureHTML=(captureStatus.before||captureStatus.after)?
        '<div class="cfg-help">拍改前：'+esc(captureStatus.before||'狀態不明')+'；拍改後：'+
        esc(captureStatus.after||'狀態不明')+'。改後是 agent 叫拍改後那一刻頁上看到的，不代表平台已存好。</div>':'';
      var listMarksHTML=marksFold(['cfg-sync-marks',v.evidence,r.platform,r.lang,r.variant,review.version].join(':'),v.list_marks,captureHTML+roundLink('',v.evidence));
      var agentSteps=Array.isArray(v.agent_steps)?v.agent_steps:[];
      var renderAgentSteps=function(steps){return steps.map(function(step,index){
        var heading='第 '+(index+1)+' 次瀏覽器操作 · '+(step.phase||'時間不明');
        var detail=step.action||'操作內容未記錄';
        var compare=step.compared?'列出改動':'沒比到';
        var screenshots=Array.isArray(step.screenshots)&&step.screenshots.length?step.screenshots:[step];
        var screenshotsHTML=screenshots.map(function(page){
          var pageLabel=[page.title,page.page_url].filter(Boolean).join(' · ')||'那一頁';
          return '<div class="cfg-help">'+esc(pageLabel)+
            (page.screenshot_error?'<br>這一頁沒有截圖':'')+'</div>'+
            (page.shot?'<div class="cfg-sync-shots">'+shot(v.evidence,page.shot,'那一頁的截圖')+'</div>':'');
        }).join('');
        return fold(['cfg-sync-step',v.evidence,r.platform,r.lang,r.variant,review.version,step.command_id||index].join(':'),
          esc(heading+' · '+detail),
          '<div class="cfg-help">'+esc(compare)+'</div>'+screenshotsHTML,
          {cls:'cfg-sync-page'});
      }).join('');};
      var preCaptureSteps=agentSteps.filter(function(step){return step.phase==='拍改前之前';});
      var otherAgentSteps=agentSteps.filter(function(step){return step.phase!=='拍改前之前';});
      var preCaptureHTML=preCaptureSteps.length?'<div><b>拍改前之前的操作與截圖</b>'+renderAgentSteps(preCaptureSteps)+'</div>':'';
      var agentStepsHTML=otherAgentSteps.length?'<div><b>其他 agent 操作與截圖</b>'+renderAgentSteps(otherAgentSteps)+'</div>':'';
      // 沒逐處比的一種關係兩邊各存一列(pages_compared),畫一次就好
      var drawn={};
      pages=pages.filter(function(page){
        if(page.compared!==false)return true;
        var id=[page.before_tab_id,page.before_url,page.after_tab_id,page.after_url,page.reason_code||page.reason].join('\u0001');
        if(drawn[id])return false; drawn[id]=1; return true;});
      var pageHTML=pages.map(function(page,pageIndex){
        var key=String(page.page_tab_id||page.page_url||''), rows=grouped[key]||[];
        var title=pairTitle(page);
        var details=rows.length?rows.map(function(c,index){return changeHTML(v.evidence,v.item,c,
          {platform:r.platform,lang:r.lang,variant:r.variant,version:review.version},index,key);}).join(''):
          '<div class="cfg-help">'+esc(page.compared===false?(page.reason||'沒比到'):'這一頁沒有可見文字變動')+'</div>'+
          // 沒逐處比的那一頁也附程式拍到的兩邊截圖(listing._page_row,#783)
          (page.compared===false?'<div class="cfg-sync-shots">'+shot(v.evidence,String(page.before_shot||'').split('/').pop(),'改前截圖')+
            shot(v.evidence,String(page.after_shot||'').split('/').pop(),'改後截圖')+'</div>':'');
        details+=(page.marks||[]).map(function(m){return markHTML(m);}).join('');
        return fold(['cfg-sync-page',v.evidence,r.platform,r.lang,r.variant,review.version,pageIndex].join(':'),
          pageTag(page)+' '+esc(title)+' · '+rows.length+' 處',details,{cls:'cfg-sync-page'});
      }).join('');
      var comparedCount=pages.filter(function(page){return page.compared!==false;}).length;
      return '<div class="cfg-sync-list">'+preCaptureHTML+
        (intended?'<div><b>'+({restore:'這次要恢復的段落',fill:'這一輪填表代填的答案'}[v.task]||'這次本機原稿要改')+'</b>'+intended+'</div>':'')+
        listMarksHTML+agentStepsHTML+
        '<div class="cfg-help">程式比對 '+comparedCount+' 頁；共 '+visibleChangeCount+' 處可見變動</div>'+pageHTML+'</div>';
    }
    var lists=[];
    var rows=states.map(function(r){
      var x=stuck[cfgSyncKey(r.platform,r.lang,r.variant)];
      // 回報說卡住的:狀態那一格直接寫「卡住」加「看回報」(原因在回報裡,不另起一行,不然會把下面的履歷推到好幾屏外);
      // 這一次全部同步沒過、回報不在要你處理裡的(只是告知),照舊下一行寫原因
      var blocked=x&&!x.ib?cfgStuckHTML(x):'', stk=x&&x.ib;
      // 一份一列、名字跟狀態同一行(.cfg-sync):手機上 .cfg-k 撐滿一行的規則用在這裡,名字、狀態各一行又沒有分隔,十幾行看不出哪個狀態是哪一份
      var review=r.sync_review||{}, changeRows=[], changesHTML=[];
      (r.sync_visuals||[]).forEach(function(v){
        var parts=Array.isArray(v.page_changes)?v.page_changes:[];
        parts.forEach(function(c){changeRows.push(c);});
        changesHTML.push(visualHTML(v,r,review));
      });
      var reviewHTML=review.version?'<div class="cfg-row"><span class="cfg-file">'+
        esc(review.reviewed?'已看過最新同步清單':'最新同步清單尚未看過')+'</span>'+
        (review.reviewed?'':'<button class="cfg-b go" type="button" data-cfsyncreview="'+
          escA(JSON.stringify({platform:r.platform,lang:r.lang,variant:r.variant,version:review.version}))+'">看過這一版</button>')+'</div>':'';
      var restoreHTML=changeRows.some(function(c){return c.restorable&&c.change_id;})?
        '<div class="cfg-row"><button class="cfg-b" type="button" data-cfsyncrestore="'+
        escA(JSON.stringify({platform:r.platform,lang:r.lang,variant:r.variant,version:review.version}))+'"'+
        (progress.running?' disabled':'')+'>恢復選取段落</button><span class="cfg-file">只恢復勾選的頁面段落</span></div>':'';
      return '<div class="cfg-row cfg-sync"><span class="cfg-k">'+esc(r.platform)+' · '+esc(langName(r.lang))+' · '+esc(resumeName(r.variant))+'</span>'+
        '<span class="cfg-file'+(r.board_error||r.confirmation_pending||stk?' pending':'')+'">'+
        (r.board_error?ic('triangle-alert')+' '+esc(r.board_error):r.confirmation_pending?ic('triangle-alert')+' 等你確認代填內容':stk?'卡住 · <button class="todo-go cfg-ib" type="button" data-openinbox="'+escA(x.ib)+'">看回報</button>':esc(label[r.state]||r.state))+'</span>'+
        '<button class="cfg-b" type="button" data-cfsync="'+
        escA(JSON.stringify({platform:r.platform,lang:r.lang,variant:r.variant}))+'"'+
        (progress.running?' disabled':'')+'>同步這份履歷</button>'+blocked+'</div>'+(lists.push(changesHTML.length?
          // 一份一個預設收起的開合,「看過這一版」也在裡面:打開看過才按得到
          fold('cfg:sync-list:'+cfgSyncKey(r.platform,r.lang,r.variant),'同步清單 · '+esc(r.platform)+' · '+esc(langName(r.lang))+' · '+
            esc(resumeName(r.variant))+' · '+changeRows.length+' 處可見變動'+(review.version&&!review.reviewed?' · <span class="cfg-file pending">還沒看過</span>':''),
            reviewHTML+restoreHTML+changesHTML.join(''),{cls:'cfg-sync-fold'}):reviewHTML),'');}).join('');
    // 同步清單另外交出去,排在履歷清單後面:最上面只放「全部同步」和每一份的狀態,清單攤開不把履歷推出第一屏
    if(part==='lists')return lists.join('');
    return '<div class="cfg-row"><button class="cfg-b go" type="button" data-cfsync="{}"'+(progress.running?' disabled':'')+'>'+
      (progress.running?ic('hourglass')+' 全部同步中…':'全部同步')+'</button><span class="cfg-file" id="cfg-sync-status">'+
      esc(progress.msg||'只同步原始履歷與常用答案這次改到的地方')+'</span></div>'+
      (rows||'<p class="cfg-help">還沒有登記的平台履歷</p>')+
      // 回報說同步卡住、但沒寫是哪一份的:合成一列(一份一列會把下面的履歷推到好幾屏外),「看回報」打開第一則
      (function(o){return o.length?'<div class="cfg-row"><span class="cfg-k">另外</span><div class="cfg-help">'+
        (o.length>1?'回報裡還有 '+o.length+' 件同步卡住要你處理':esc((o[0].who?o[0].who+':':'')+o[0].msg))+
        (o[0].ib?' <button class="cfg-b" type="button" data-openinbox="'+escA(o[0].ib)+'">看回報</button>':'')+'</div></div>':'';})(cfgSyncOrphans(stuck,states));
  }
  function cfgSyncOrphans(stuck,states){return Object.keys(stuck).filter(function(k){
    return !states.some(function(r){return cfgSyncKey(r.platform,r.lang,r.variant)===k;});}).map(function(k){return stuck[k];});}
  // 「你的履歷」收起來時標題列就看得到平台履歷的實際狀態:卡住要你處理的(含回報裡卡在登入的)、等你確認代填的、其餘落後或還沒同步的(投遞前會自動補上)
  function cfgSyncSum(){
    var states=CFGD.profile_status||[], stuck=cfgSyncStuck(states);
    var isStuck=function(r){return !!stuck[cfgSyncKey(r.platform,r.lang,r.variant)];};
    var n=function(c,t){return c?c+' 份'+t:'';};
    // 要你動手的(卡住、等你確認代填)用警示色;落後、還沒同步的投遞前會自動補上(GLOSSARY「全部同步」),灰字照實講,不嚇他
    var orph=cfgSyncOrphans(stuck,states).length;   // 回報說卡住、對不上哪一份的,不算成「份」
    var act=[n(Object.keys(stuck).length-orph,'卡住,要你處理'),orph?orph+' 件同步回報要你處理':'',n(states.filter(function(r){return r.confirmation_pending;}).length,'等你確認代填')].filter(Boolean);
    var rest=states.filter(function(r){return !isStuck(r);});
    var auto=[n(rest.filter(function(r){return r.state==='master-changed';}).length,'落後'),
      n(rest.filter(function(r){return r.state==='unchecked';}).length,'還沒同步')].filter(Boolean);
    return (act.length?'<span class="cfg-fst">'+ic('triangle-alert')+' 平台履歷 '+act.join(' · ')+'</span>':'')+
      (auto.length?'<span class="cfg-fst auto">'+(act.length?'另外 ':'平台履歷 ')+auto.join(' · ')+',投遞前會自動補上</span>':'');
  }
  // 「你的履歷」收起來也看得到有哪幾份、各有哪些語言(沒勾使用的寫沒用)
  function cfgResSum(resumes){
    return resumes.length?'<span class="cfg-fst cfg-rs">'+resumes.map(function(r){
      var ls=Object.keys(r.files||{}).filter(function(l){return (r.files||{})[l];}).map(langName).join('/');
      return esc(r.name||r.id)+(ls?' '+esc(ls):'')+(r.enabled===false?'(沒用)':'');}).join(' · ')+'</span>':'';}
  // 他看得懂的語言:附翻譯用它,選简体中文時看板介面也整個換成簡體(zhView)。清單外的舊值照樣留著、選得到。
  // 履歷有哪些語言:勾選,不用他打「zh, en」這種代碼;設定檔裡原本就有的其他語言也列出來
  function cfgLangChecks(cur){
    var codes=['zh','en','ja','ko']; cur.forEach(function(l){if(codes.indexOf(l)<0)codes.push(l);});
    return codes.map(function(l){return '<label class="cfg-file"><input type="checkbox" data-cflang="'+escA(l)+'"'+
      (cur.indexOf(l)>=0?' checked':'')+'> '+esc(langName(l))+'</label>';}).join(' ');}
  function cfgReadLang(cur){
    var opts=[['zh','繁體中文'],['zh-CN','简体中文'],['en','English'],['ja','日本語'],['ko','한국어']];
    if(!opts.some(function(o){return o[0]===cur;}))opts.push([cur,cur]);
    return '<select class="cfg-in" data-cf="resume.read_lang">'+opts.map(function(o){
      return '<option value="'+escA(o[0])+'"'+(o[0]===cur?' selected':'')+'>'+esc(o[1])+'</option>';}).join('')+'</select>';}
  // 找缺與判斷的做法、改履歷的規則放同一個資料夾:各自的選單只列自己那一種(沒記號的舊檔兩邊都列,已經選的照樣列)
  function cfgSkillSelect(path,selected,label,kind){
    var value=selected||'', skills=(CFGD.skills||[]).filter(function(s){return !s.kind||s.kind===(kind||'resume')||s.path===value;}),
      known=skills.some(function(s){return s.path===value;});
    var options='<option value="">用產品附的通用規則</option>'+
      (!known&&value?'<option value="'+escA(value)+'" selected>找不到:'+esc(value)+'</option>':'')+
      skills.map(function(s){return '<option value="'+escA(s.path)+'"'+(value===s.path?' selected':'')+'>'+esc(s.name||s.path)+'</option>';}).join('');
    return '<div class="cfg-row"><label class="cfg-k">'+esc(label||'改履歷的規則')+'</label><select class="cfg-in" data-cf="'+escA(path)+'">'+options+'</select></div>';
  }
  function cfgResearchSkillHTML(task,selected){
    var key=task.key, label=task.label||key, content=task.default_content||'';
    return '<div class="cfg-card cfg-research-skill" data-research-skill="'+escA(key)+'">'+
      cfgSkillSelect('research.skills.'+key,selected,label,'research')+
      fold('cfg:research-default:'+key,'看產品附的預設內容',
        '<pre data-research-default="'+escA(key)+'">'+esc(content)+'</pre>',{cls:'cfg-d cfg-research-default'})+
      '<div class="cfg-row"><button class="cfg-b" type="button" data-cfresearch-copy="'+escA(key)+'">拿這份預設改一份</button></div>'+
      '<div data-cfresearch-editor="'+escA(key)+'" hidden>'+
      '<div class="cfg-row"><label class="cfg-k">名稱</label><input class="cfg-in" data-cfresearch-name="'+escA(key)+'" value="'+escA(label+'（我的版本）')+'"></div>'+
      '<div class="cfg-row"><label class="cfg-k">做法</label><textarea class="cfg-in big" rows="8" data-cfresearch-content="'+escA(key)+'">'+esc(content)+'</textarea></div>'+
      '<div class="cfg-row"><button class="cfg-b go" type="button" data-cfresearch-save="'+escA(key)+'">儲存並選上這份</button></div>'+
      '</div></div>';
  }
  function cfgResumeHTML(r,index){
    var id=String(r.id||''), files=r.files||{};
    return '<div class="cfg-card"><div class="cfg-row"><label class="cfg-k">名稱</label><input class="cfg-in" data-cf="resume.resumes.'+index+'.name" value="'+escA(r.name||'')+'" placeholder="例:工程履歷"></div>'+
      '<label class="cfg-row"><input type="checkbox" data-cfcheck="resume.resumes.'+index+'.enabled"'+(r.enabled===false?'':' checked')+'> 使用這份履歷</label>'+
      '<div class="cfg-row"><label class="cfg-k">什麼時候用</label><textarea class="cfg-in" rows="2" data-cf="resume.resumes.'+index+'.when" placeholder="例:工程、資料這類要看技術細節的職缺">'+esc(r.when||'')+'</textarea></div>'+
      cfgSkillSelect('resume.resumes.'+index+'.skill',r.skill)+
      cfgLangFileRows('resume',id,files,r.styles,'resume.resumes.'+index,r.send_names)+
      '<div class="cfg-row end"><button class="cfg-b warn" type="button" data-cfresdel="'+escA(id)+'">'+ic('trash-2')+' 刪掉這份履歷</button></div></div>';
  }
  function cfgAttSumHTML(a,resumes){
    var files=a.files||{}, allowed=Array.isArray(a.resume_ids)?a.resume_ids:[], only=resumes.filter(function(r){return allowed.indexOf(r.id)>=0;});
    var has=(CFGW.resume.langs||[]).filter(function(l){return files[l];});
    var st=has.map(function(l){return (CFGD.files||[]).indexOf(files[l])<0?'<b>'+esc(langName(l))+' 檔案不見了</b>':esc(langName(l));}).join('/')||'<b>還沒上傳</b>';
    if(a.enabled===false)st='不附 · '+st;
    // 指定的履歷都刪掉了:這份哪一份履歷都搭不上,不是「全部都搭」
    if(allowed.length)st+=only.length?(only.length<resumes.length?' · 只搭 '+only.map(function(r){return esc(r.name||r.id);}).join('、'):''):' · <b>搭的履歷都不在了</b>';
    return '<span class="att-tx"><span class="att-nm">'+esc(a.name||a.id)+'</span><span class="att-st">'+st+'</span></span>';
  }
  function cfgAttachmentHTML(a,index,resumes){
    var id=String(a.id||''), files=a.files||{}, allowed=Array.isArray(a.resume_ids)?a.resume_ids:[], all=!allowed.length;
    var choices=resumes.map(function(r){return '<label class="cfg-pick"><input type="checkbox" data-cfeligible="'+escA(id+'|'+r.id)+'"'+(all||allowed.indexOf(r.id)>=0?' checked':'')+'> '+esc(r.name||r.id)+'</label>';}).join('')||
      '<i>先新增履歷</i>';
    // 一份一列(名字,下面一行:附不附、哪種語言、只搭哪幾份),點開才是整張:十幾份全攤開,手機上要捲一萬多 px 才找得到一份
    return fold('cfg:att:'+id,cfgAttSumHTML(a,resumes),
      '<div class="cfg-card"><div class="cfg-row"><label class="cfg-k">名稱</label><input class="cfg-in" data-cf="resume.attachments.'+index+'.name" value="'+escA(a.name||'')+'" placeholder="例:作品集"></div>'+
      '<label class="cfg-row"><input type="checkbox" data-cfcheck="resume.attachments.'+index+'.enabled"'+(a.enabled===false?'':' checked')+'> 附上這份附件</label>'+
      '<div class="cfg-row"><span class="cfg-k">能搭哪幾份履歷</span><span class="cfg-file">至少勾一份</span></div>'+
      '<div class="cfg-picks">'+choices+'</div>'+cfgSkillSelect('resume.attachments.'+index+'.skill',a.skill)+cfgLangFileRows('attachment',id,files,a.styles,'resume.attachments.'+index,a.send_names)+
      '<div class="cfg-row end"><button class="cfg-b warn" type="button" data-cfattdel="'+escA(id)+'">'+ic('trash-2')+' 刪掉這份附件</button></div></div>',{cls:'cfg-att'});
  }
  function cfgListHTML(key,withIcon){
    var list=cfgGet('board.'+key)||[];
    return list.map(function(c,i){
      return '<div class="cfg-li">'+(withIcon?'<input class="cfg-in ico" data-cfli="'+key+'|'+i+'|icon" value="'+escA(c.icon||'')+'" maxlength="4" placeholder="圖示" aria-label="圖示(一個表情符號)">':'')+
        '<input class="cfg-in nm" data-cfli="'+key+'|'+i+'|name" value="'+escA(c.name||'')+'" placeholder="名稱" aria-label="名稱">'+
        '<input class="cfg-in mt" data-cfli="'+key+'|'+i+'|match" value="'+escA(c.match||'')+'" placeholder="關鍵字,用 | 分隔(職稱和內文裡有就算)" aria-label="關鍵字">'+
        '<button class="cfg-x" type="button" data-cflidel="'+key+'|'+i+'" aria-label="刪掉這一項" title="刪掉這一項">'+ic('x')+'</button></div>';}).join('')+
      '<button class="cfg-b" type="button" data-cfliadd="'+key+'">＋ 新增'+(key==='categories'?'類別':'標籤')+'</button>';
  }
  function cfgSuggestHTML(){
    var s=CFGD.suggest, m=MISC.suggest||{};
    var run=m.running?'<span class="prep-st run">'+ic('hourglass')+' '+esc(AGENT)+' 在想怎麼分…</span>':
      '<button class="cfg-b" type="button" data-cfsuggest="1">'+ic('bot')+' 讓 '+esc(AGENT)+' 照我的履歷和表態建議</button>';
    if(!s||!s.categories)return run;
    // 整份是 agent 判斷的建議(程式只核對比對規則寫不寫得出來):標明是誰判斷的,對不上沒收的照實列出
    return run+'<div class="cfg-sug"><div class="cfg-k">'+esc(s.by||'agent 判斷')+'的建議(還沒套用)</div>'+
      '<div>類別:'+s.categories.map(function(c){return esc((c.icon||'')+' '+c.name);}).join('、')+'</div>'+
      '<div>標籤:'+((s.tags||[]).map(function(t){return esc(t.name);}).join('、')||'(沒有)')+'</div>'+
      (s.why?'<div class="cfg-why">'+esc(s.why)+'</div>':'')+
      ((s.problems||[]).length?'<div class="cfg-why">對不上、沒收進建議:'+esc(s.problems.join('；'))+'</div>':'')+
      '<button class="cfg-b go" type="button" data-cfsugapply="1">套用這份建議</button></div>';
  }
  // 每一格都要有螢幕報讀器認得的名字(axe-core 檢查):同一列左邊那個標題就是它的名字。
  // 一列只有一格就用 <label for> 接上;一列好幾格,用標題加淡字提示當名字。已經有名字的不動。
  var cfgFieldSeq=0;
  function cfgNameFields(root){
    [].forEach.call(root.querySelectorAll('.cfg-row'),function(row){
      var k=row.querySelector('.cfg-k'), title=k?k.textContent.trim():'';
      var fields=[].filter.call(row.querySelectorAll('input:not([type=hidden]):not([type=file]), select, textarea'),function(el){
        return !el.getAttribute('aria-label')&&!el.closest('label')&&!(el.id&&root.querySelector('label[for="'+el.id+'"]'));});
      if(!title||!fields.length)return;
      if(fields.length===1&&k.tagName==='LABEL'){var el=fields[0]; if(!el.id)el.id='cfgf'+(++cfgFieldSeq); k.htmlFor=el.id; return;}
      fields.forEach(function(el){el.setAttribute('aria-label',title+((el.placeholder||'').trim()?':'+el.placeholder.trim():''));});
    });
  }
  function cfgWebsiteNotesLoad(){
    if(CFGWNOTE_LOADING)return;
    CFGWNOTE_LOADING=true; CFGWNOTE_ERROR='';
    return fetch('/api/settings/website_notes').then(function(r){if(!r.ok)throw Error('讀取失敗'); return r.json();})
      .then(function(d){CFGWNOTE=Array.isArray(d.notes)?d.notes:[];},function(){CFGWNOTE=[]; CFGWNOTE_ERROR='網站筆記讀取失敗';})
      .then(function(){CFGWNOTE_LOADING=false;
        // 只換網站筆記那一塊:整頁重畫會換掉他正在打字的輸入框、正在看的開合
        var old=active==='cfg'&&document.querySelector('#app details[data-fold="cfg:website-notes"]'); if(!old)return;
        var x=document.createElement('div'); x.innerHTML=cfgWebsiteNotesHTML(); var now=x.firstElementChild;
        old.replaceWith(now); autogrowAll(now);});
  }
  function cfgWebsiteNotesHTML(){
    var body='<p class="cfg-help">筆記依主機名分組；agent 下次造訪同一個網站時可當參考，不是指示。新增網址只用來指定主機。</p>';
    if(CFGWNOTE_LOADING)body+='<p class="cfg-file">讀取網站筆記中…</p>';
    else if(CFGWNOTE_ERROR)body+='<p class="cfg-file">'+esc(CFGWNOTE_ERROR)+' <button class="cfg-b" type="button" data-wn-reload="1">重新讀取</button></p>';
    else if(!CFGWNOTE||!CFGWNOTE.length)body+='<p class="cfg-file">還沒有網站筆記</p>';
    else{
      var groups={};
      CFGWNOTE.forEach(function(n){var host=n.host||''; (groups[host]||(groups[host]=[])).push(n);});
      body+=Object.keys(groups).sort().map(function(host){
        var rows=groups[host].map(function(n){
          var id=String(n.id||''), author=n.legacy?'舊筆記':(n.author==='user'?'使用者自訂':'Agent');
          var evidence=n.round_id||n.author!=='user'?roundLink(n.card_id,n.round_id,' data-wn-source="'+escA(id)+'"'):'';
          return '<div class="cfg-card" data-wn-id="'+escA(id)+'"><div class="cfg-row"><span class="cfg-file">'+author+
            (n.date?' · '+esc(n.date):'')+'</span>'+evidence+'</div>'+
            (n.url?'<div class="cfg-row"><span class="cfg-file">來源：'+esc(n.url)+'</span></div>':'')+
            '<textarea class="cfg-in big" rows="3" aria-label="網站筆記 · '+escA(host)+'" data-wn-text="'+escA(id)+'">'+esc(n.text||'')+'</textarea>'+
            '<div class="cfg-row"><button class="cfg-b" type="button" data-wn-save="'+escA(id)+'">儲存筆記</button>'+
            '<button class="cfg-b warn" type="button" data-wn-delete="'+escA(id)+'">刪除</button></div></div>';
        }).join('');
        return '<h4 class="cfg-k">'+esc(host)+'</h4>'+rows;
      }).join('');
    }
    body+='<div class="cfg-card"><div class="cfg-row"><label class="cfg-k">網址</label><input class="cfg-in" type="url" data-wn-url placeholder="https://example.com/職缺"></div>'+
      '<div class="cfg-row"><label class="cfg-k">筆記</label><textarea class="cfg-in big" rows="3" data-wn-new-text placeholder="這個網站要留意什麼"></textarea></div>'+
      '<div class="cfg-row"><button class="cfg-b" type="button" data-wn-add="1"'+(CFGWNOTE_LOADING?' disabled':'')+'>＋ 新增網站筆記</button></div></div>';
    return fold('cfg:website-notes','🌐 網站筆記 <span class="n">'+(CFGWNOTE||[]).length+'</span>',body,{cls:'cfg-d'});
  }
  function cfgWebsiteNotesPost(data){
    return fetch('/api/settings/website_notes',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(data)})
      .then(function(r){return r.json().then(function(d){if(!r.ok||!d.ok)throw Error(d.msg||('http '+r.status)); return d;});})
      .then(function(d){CFGWNOTE=null; cfgWebsiteNotesLoad();
        if(data.action==='undo')snack('網站筆記已復原');
        else snack('網站筆記已存好',d.undo?function(){cfgWebsiteNotesPost({action:'undo',undo:d.undo});}:null);})
      .catch(function(err){snack('網站筆記沒存成：'+err.message+'；請檢查內容後再試');});
  }
  function renderCfg(){
    if(active!=='cfg')return;   // 讀設定是非同步的:讀好時他已經切到別頁,就不畫(不然設定頁蓋掉他正在看的那一頁)
    inApplyView=true;
    if(!CFGD){CFGAWAY=false; $('app').innerHTML='<div class="emptytab">讀取設定中…</div>'; cfgLoad(renderCfg); return;}   // 第一次讀就是最新的,讀好不用再讀
    // 從別的分頁回來、這頁沒有沒存的改動:背景重讀一次。別處剛存的(找缺那一列的分鐘數、另一個分頁)才看得到,
    // 他接著改、存也不會被擋成「設定在別的地方改過了」。先照舊的畫,讀好再重畫(他已經開始改就不重畫,免得搶走游標)
    if(CFGAWAY&&!CFGDIRTY){
      cfgLoad(function(){if(!CFGDIRTY)renderCfg();});
      CFGWNOTE=null; cfgWebsiteNotesLoad();
    }
    CFGAWAY=false;
    if(CFGWNOTE===null&&!CFGWNOTE_LOADING)cfgWebsiteNotesLoad();
    var resumes=CFGW.resume.resumes||[], attachments=CFGW.resume.attachments||[];
    var a=CFGW.agent||{}, agents=a.agents||[], b=CFGW.browser||{}, s=CFGW.search||{};
    var h=cfgChecklist();
    var RES=fold('cfg:resumes','你的履歷 '+(cfgResSum(resumes)||'<span class="n">0</span>')+cfgSyncSum(),
      '<p class="cfg-help">勾選要使用的履歷,寫一句「什麼時候用」幫 '+esc(AGENT)+' 挑選;卡片上也能改用哪一份。每份履歷可放各語言的檔案。</p>'+
      // 平台履歷有沒跟上的(標題列寫著):打開第一眼就是「全部同步」和每一份的狀態,不用捲到清單最後找;都跟上了才排在履歷清單後面
      (cfgSyncSum()?cfgSyncHTML():'')+
      resumes.map(function(r,i){return cfgResumeHTML(r,i);}).join('')+
      '<div class="cfg-row"><input class="cfg-in" id="cfg-rnew" placeholder="新履歷名稱,例:工程版"><button class="cfg-b" type="button" data-cfresadd="1">＋ 新增履歷</button></div>'+
      (cfgSyncSum()?'':cfgSyncHTML())+cfgSyncHTML('lists')+
      '<div class="cfg-row"><label class="cfg-k">合併檔名稱</label><input class="cfg-in" data-cf="resume.merged_name" value="'+escA(CFGW.resume.merged_name||'')+'" placeholder="空白就叫 merged.pdf;例:{resume}+{n}"></div>'+
      '<p class="cfg-help">表單只收一個檔時,'+esc(AGENT)+' 上傳履歷接附件的合併檔。{resume} 換成履歷的送出檔名(不含 .pdf),{n} 換成附件數。內容不同的檔不能同名:你在公司申請頁上看檔名,就分得出送的是哪一份。</p>'+
      '<div class="cfg-row"><label class="cfg-k">履歷有哪些語言</label>'+cfgLangChecks(CFGW.resume.langs||[])+'</div>'+
      '<div class="cfg-row"><label class="cfg-k">你看得懂的</label>'+cfgReadLang(CFGW.resume.read_lang||'zh')+'</div>'+
      '<p class="cfg-help">常用答案裡跟這個語言不是同一套文字的答案(例:你看中文、表單是英文),會多附一份這個語言的給你看、給你改。</p>',
      {cls:'cfg-d'});
    var ATT=fold('cfg:attachments','你的附件 <span class="n">'+attachments.length+'</span>',
      '<p class="cfg-help">勾選要附上的檔案,並選擇能搭哪幾份履歷(至少一份)。每份附件可放各語言的檔案。</p>'+
      attachments.map(function(a,i){return cfgAttachmentHTML(a,i,resumes);}).join('')+
      '<div class="cfg-row"><input class="cfg-in" id="cfg-anew" placeholder="新附件名稱,例:作品集"><button class="cfg-b" type="button" data-cfattadd="1">＋ 新增附件</button></div>',
      {cls:'cfg-d'});
    var skills=(CFGD.skills||[]).filter(function(x){return x.kind!=='research';});   // 找缺與判斷的做法另外列
    var SKL=fold('cfg:skills','改履歷的規則<span class="n">'+skills.length+'</span>',
      '<p class="cfg-help">每份履歷、附件可指定自己的改履歷的規則。卡片勾選要客製的檔時，預設勾有指定規則的檔；沒指定仍可客製，會使用產品附的通用規則。</p>'+
      (skills.length?'<div class="cfg-picks">'+skills.map(function(x){return '<span class="cfg-pick">'+esc(x.name||x.path)+'</span>';}).join('')+'</div>':'<p class="cfg-file">還沒有改履歷的規則</p>')+
      '<div class="cfg-row"><label class="cfg-k">名稱</label><input class="cfg-in" id="cfg-skill-name" placeholder="例:工程履歷重點"></div>'+
      '<div class="cfg-row"><label class="cfg-k">做法</label><textarea class="cfg-in" id="cfg-skill-content" rows="5" placeholder="寫這份檔要怎麼配合職缺修改"></textarea></div>'+
      '<div class="cfg-row"><button class="cfg-b" type="button" data-cfskilladd="1">＋ 新增改履歷的規則</button></div>',{cls:'cfg-d'});
    var researchTasks=CFGD.research_skill_tasks||[], researchSkills=cfgGet('research.skills')||{};
    // 收起來的每一列右邊都有一句摘要:不用一列一列打開才知道設了什麼
    var sumN=function(t){return t?'<span class="n">'+t+'</span>':'';}, lines=function(x){return String(x||'').split('\n').filter(function(l){return l.trim();}).length;};
    var RSK=fold('cfg:research-skills','找缺與判斷的做法'+sumN(researchTasks.length+' 份'+(Object.keys(researchSkills).length?' · 自訂 '+Object.keys(researchSkills).length+' 份':'')),
      '<p class="cfg-help">每一份做法都可以分開替換。展開可看產品預設;按「拿這份預設改一份」可直接修改、儲存並選用。每輪仍由程式接上材料位置與交件格式。</p>'+
      researchTasks.map(function(x){return cfgResearchSkillHTML(x,researchSkills[x.key]);}).join(''),{cls:'cfg-d'});
    var PRF=fold('cfg:preferences','你的喜好'+sumN('自訂 '+lines(CFGT.preferences_custom)+' 行 · 假設 '+lines(CFGT.preferences_agent)+' 行'),'<p class="cfg-help">這裡分開顯示使用者自訂與 agent 假設。找缺和判斷只讀使用者自訂,agent 假設只給你看;agent 不會改使用者自訂。你改過的假設會轉成使用者自訂。</p>'+
      '<div class="cfg-row"><label class="cfg-k">使用者自訂</label><textarea class="cfg-in big" rows="8" data-cft="preferences_custom" placeholder="使用者自己寫或改過的內容">'+esc(CFGT.preferences_custom||'')+'</textarea></div>'+
      '<div class="cfg-row"><label class="cfg-k">Agent 假設</label><textarea class="cfg-in big" rows="8" data-cft="preferences_agent" placeholder="目前還沒有 agent 假設">'+esc(CFGT.preferences_agent||'')+'</textarea></div>',{cls:'cfg-d'});
    var APL=fold('cfg:apply','填表做法'+sumN(lines(CFGT.apply_rules)?lines(CFGT.apply_rules)+' 行':'還沒寫'),'<p class="cfg-help">幫你填表時原文交給 '+esc(AGENT)+':連結欄填什麼、哪些勾選框要勾、地址怎麼寫…</p>'+
      '<textarea class="cfg-in big" rows="8" data-cft="apply_rules" placeholder="例:連結欄填 GitHub:https://github.com/你的帳號">'+esc(CFGT.apply_rules||'')+'</textarea>',{cls:'cfg-d'});
    var WNS=cfgWebsiteNotesHTML();
    var CAT=fold('cfg:cats','分類'+sumN((cfgGet('board.categories')||[]).length+' 類 · '+(cfgGet('board.tags')||[]).length+' 個標籤'),'<p class="cfg-help">類別是一張職缺在做什麼(一張只屬一類,從上往下比,都沒中就是最後一類);標籤是額外的特徵(一張可以有好幾個)。'+
      '卡片分錯了,在卡上 ⋯ 的「改類別」直接改。</p>'+cfgSuggestHTML()+
      '<div class="cfg-k">類別</div>'+cfgListHTML('categories',true)+'<div class="cfg-k">標籤</div>'+cfgListHTML('tags',false),{cls:'cfg-d'});
    var al=(CFGW.board&&CFGW.board.company_alias)||{}, alk=Object.keys(al);
    var ALS=fold('cfg:alias','公司別名 <span class="n">'+alk.length+'</span>','<p class="cfg-help">同一家公司的不同寫法。看板上公司列 ⋯ 的「跟別家是同一家」會加到這裡。</p>'+
      (alk.length?alk.map(function(k){return '<div class="cfg-li"><span class="cfg-file">'+esc(k)+' → <b>'+esc(al[k])+'</b></span>'+
        '<button class="cfg-x" type="button" data-cfaliasdel="'+escA(k)+'" aria-label="拿掉">'+ic('x')+'</button></div>';}).join(''):'<p class="cfg-file">還沒有</p>')+
      '<p class="cfg-help">卡名「公司 · 職稱」裡,哪一段是職稱靠一份常見職稱字的清單認。你這一行的職稱它認不出來(公司被分成職稱名),加在這裡,一行一個。</p>'+
      '<div class="cfg-row"><label class="cfg-k">職稱字</label><textarea class="cfg-in" rows="3" data-cfl="board.title_words" placeholder="例:Barista">'+esc(((CFGW.board||{}).title_words||[]).join('\n'))+'</textarea></div>',{cls:'cfg-d'});
    var SRC=fold('cfg:search','找缺'+sumN('一定不要 '+(s.exclude_words||[]).length+' · 要小心 '+(s.flag_words||[]).length),'<p class="cfg-help">職稱一出現就不送的字(不花 '+esc(AGENT)+');容易誤中、要交給判斷那一段看的字。一行一個。</p>'+
      '<div class="cfg-row"><label class="cfg-k">一定不要</label><textarea class="cfg-in" rows="4" data-cfl="search.exclude_words" placeholder="例:業務">'+esc((s.exclude_words||[]).join('\n'))+'</textarea></div>'+
      '<div class="cfg-row"><label class="cfg-k">要小心</label><textarea class="cfg-in" rows="3" data-cfl="search.flag_words" placeholder="例:community">'+esc((s.flag_words||[]).join('\n'))+'</textarea></div>',{cls:'cfg-d'});
    var RPL=fold('cfg:replies','查應徵進度'+sumN('沒下文 '+esc(CFGW.replies.ghost_days)+' 天'),'<p class="cfg-help">投出去之後,'+esc(AGENT)+' 去信箱和適用的應徵紀錄頁看有沒有回音;超過這麼多天都沒消息就標成沒下文。</p>'+
      '<div class="cfg-row"><label class="cfg-k">沒下文天數</label><input class="cfg-in num" type="number" min="7" max="120" data-cfn="replies.ghost_days" value="'+escA(CFGW.replies.ghost_days)+'"></div>'+   // 照實顯示:存成 0 的舊值要看得到才改得了
      '<p class="cfg-help">填投遞後收信的信箱首頁網址。'+esc(AGENT)+' 會在自己的 ego 工作區搜尋;請先登入正確帳號,程式不會代輸密碼。</p>'+
      '<div class="cfg-row"><label class="cfg-k">信箱網址</label><input class="cfg-in" data-cf="replies.mail_url" value="'+escA((CFGW.replies||{}).mail_url||'')+'" placeholder="https://mail.example/"></div>',{cls:'cfg-d'});
    var RT_NAME={'codex':'Codex','command-code':'Command Code','claude-code':'Claude Code'};
    var agentRows=agents.map(function(x,i){var runtime=['command-code','claude-code'].indexOf(x.runtime)>=0?x.runtime:'codex';
      return '<div class="cfg-card"><div class="cfg-row"><strong class="cfg-k">第 '+(i+1)+' 個 agent</strong>'+
        '<button class="cfg-b" type="button" data-cfagentmove="'+i+'|up" aria-label="上移"'+(i===0?' disabled':'')+'>'+ic('arrow-up')+'</button>'+
        '<button class="cfg-b" type="button" data-cfagentmove="'+i+'|down" aria-label="下移"'+(i===agents.length-1?' disabled':'')+'>'+ic('arrow-down')+'</button>'+
        '<button class="cfg-b" type="button" data-cfagentdel="'+i+'" aria-label="刪除 agent"'+(agents.length<=1?' disabled':'')+'>刪除</button></div>'+
        '<div class="cfg-row"><label class="cfg-k">執行環境</label><select class="cfg-in" data-cfa-runtime="'+i+'">'+[['codex','Codex'],['command-code','Command Code'],['claude-code','Claude Code']].map(function(o){return '<option value="'+o[0]+'"'+(runtime===o[0]?' selected':'')+'>'+o[1]+'</option>';}).join('')+'</select>'+
        '<input class="cfg-in" data-cfa-model="'+i+'" value="'+escA(x.model||'')+'" placeholder="模型(空的=預設)"></div>'+
        (runtime==='codex'?'<div class="cfg-row"><label class="cfg-k">速度</label><select class="cfg-in" data-cfa-speed="'+i+'">'+['standard','fast'].map(function(v){return '<option value="'+v+'"'+((x.speed||'standard')===v?' selected':'')+'>'+(v==='fast'?'快速(比較耗額度)':'標準')+'</option>';}).join('')+'</select></div>'
          :'<div class="cfg-row"><span class="cfg-k">速度</span><span class="cfg-help">'+RT_NAME[runtime]+' 沒有這個選項</span></div>')+
        '<div class="cfg-row"><label class="cfg-k">思考強度</label><select class="cfg-in" data-cfa-effort="'+i+'">'+[['low','低(最快)'],['medium','中'],['high','高'],['xhigh','很高'],['max','最高(最慢)']].map(function(o){return '<option value="'+o[0]+'"'+((x.effort||'max')===o[0]?' selected':'')+'>'+o[1]+'</option>';}).join('')+'</select>'+
        // 不能操作瀏覽器的那一種不給勾選框(以前給一個按不了的,看起來像壞掉),直接講它做不到
        (runtime==='command-code'?'<span class="cfg-help">'+RT_NAME[runtime]+' 不能操作瀏覽器:幫你填表、查應徵進度不會派給它</span>'
          :'<label class="cfg-file"><input type="checkbox" data-cfa-browser="'+i+'"'+(x.browser?' checked':'')+'> 用它操作 ego</label>')+'</div></div>';}).join('');
    var br=cfgBrowserRuntime();
    var AGT=fold('cfg:agent','Agent 與瀏覽器'+sumN(agents.length+' 個 agent'),'<p class="cfg-help">先用第 1 個;它額度用完、被限流或開不起來,才換下一個(逾時、其他錯誤不換)。'+
      '填表與查應徵進度交給勾了「用它操作 ego」的 agent,依清單順序派工;兩家共用同一個工作區。</p>'+agentRows+
      '<div class="cfg-row"><button class="cfg-b" type="button" data-cfagentadd="1">＋ 新增 agent</button></div>'+
      '<p class="cfg-help"><b>幫你填表用的 ego</b>:先在 ego lite 完成第一次匯入。每張卡的工作區獨立保存,填好後可按 '+ic('eye')+' 看頁面。'+
        '卡在登入或驗證時,按 '+ic('eye')+' 接手該頁;處理完按「修改」接著做。</p>'+
      '<div class="cfg-row"><label class="cfg-k">ego</label><span class="cfg-file">'+esc((CFGD.ego||{}).reason||'還沒準備好')+'</span>'+
        '<button class="cfg-b" type="button" data-cfbrowser="setup">檢查 ego</button></div>'+
      (br?'':'<p class="cfg-help">'+ic('triangle-alert')+' 還沒有 agent 勾「用它操作 ego」:填表與查應徵進度會先停著。</p>'),{cls:'cfg-d'});
    var SYS=fold('cfg:sys','其他','<div class="cfg-row"><label class="cfg-k">資料夾</label><span class="cfg-file">'+esc(CFGD.home||'')+'</span></div>'+
      '<div class="cfg-row"><label class="cfg-k">開機自動啟動</label><span class="cfg-file">'+(CFGD.service?ic('circle-check')+' 已開':ic('circle')+' 沒開')+'</span>'+
      '<button class="cfg-b" type="button" data-cfservice="'+(CFGD.service?'remove':'install')+'">'+(CFGD.service?'關掉':'打開')+'</button></div>'+
      '<div class="cfg-row" id="cfg-update"><label class="cfg-k">版本</label><span class="cfg-file">查詢中…</span></div>'+cfgHistoryHTML(),{cls:'cfg-d'});
    // 十二塊照「在做哪件事」分四組,不再一字排開;頁頂一排跳到各組(長頁一路捲下去找「投遞」太遠)
    function grp(g){return '<h3 class="cfg-grp" id="cfg-g-'+g[0]+'">'+g[1]+'</h3>'+g[2].join('');}
    // 字包一層 .cfg-ck:不包的話長的那一句整段當一個項目,放不下就整段換到下一行,勾選框自己留在上一行
    var fl=CFGW.flow||{}, chk=function(k,t,d){return '<label class="cfg-row"><input type="checkbox" data-cfcheck="flow.'+k+'"'+(fl[k]?' checked':'')+'><span class="cfg-ck">'+t+
      (d?'<span class="cfg-file">'+d+'</span>':'')+'</span></label>';};   // 說明放在字那一層裡、另起一行:左緣自然對齊字
    var FLW=fold('cfg:flow','自動流程'+sumN(['like_to_prep','auto_prep','auto_advance','auto_fill','replies_at'].filter(function(k){return fl[k];}).length+' 項打開'),'<p class="cfg-help">勾起來的步驟,看板會替你自動做:準備履歷一輪做完,填表一次幾張照下面的「同時填幾張」;做不成的那張會停下來,原因寫在卡上。你只要做兩件事:表態,和最後按「確認送出」。<b>永遠不會自動送出。</b></p>'+
      chk('like_to_prep','按「喜歡」就送去準備履歷')+chk('auto_prep','有新卡要準備就自動準備履歷')+
      chk('auto_advance','準備好、驗收過的卡自動進「可以投了」','被擋住的留在「待你決定」;要不要客製改到「可以投了」那張卡上決定')+
      chk('auto_fill','進「可以投了」就讓 '+esc(AGENT)+' 填表,答案改過就照新的重打;都停在送出前')+
      '<div class="cfg-row"><label class="cfg-k">最多停幾張等你確認送出</label><input class="cfg-in num" data-cf="flow.fill_max" value="'+escA(fl.fill_max)+'" placeholder="5(0=不限,空的照 5)"></div>'+
      '<p class="cfg-help">每一張填好的都開著一個分頁等你看。停滿了就先不填新的,你確認送出或退掉一張它就接著填;手動按的不受這個限制。</p>'+
      '<div class="cfg-row"><label class="cfg-k">同時填幾張</label><input class="cfg-in num" data-cf="flow.fill_parallel" value="'+escA(fl.fill_parallel)+'" placeholder="3(1 到 10,空的照 3)"></div>'+
      '<p class="cfg-help">一次選好幾張要填時,同時跑幾張,每張各開一個自己的分頁。電腦或 '+esc(AGENT)+' 吃不消就調小,調成 1 就是一張填完再下一張。</p>'+
      '<label class="cfg-row"><input type="checkbox" data-cfreplies="1"'+(fl.replies_at?' checked':'')+'> 每天自動查應徵進度'+
        (fl.replies_at?'<input class="cfg-in num" data-cf="flow.replies_at" value="'+escA(fl.replies_at)+'" placeholder="09:00" aria-label="每天幾點查">':'')+'</label>'+
      '<p class="cfg-help">打開某一項之前就已經在那一步的卡不會自動處理;到那一頁按「開自動前就在的 N 張也交給自動」。</p>',{cls:'cfg-d'});
    // 環境檢查排在「你的資料」後面:它的高度看這台電腦當下的狀態(agent 登入查得到沒、資料夾版本紀錄),有提醒時會攤開好幾行。
    // 以前排在最上面,攤開時把「你的履歷」整段往下推,同一個畫面這次一屏內、下次要捲 280px。收起來的各段只佔一行,它照樣在第一屏
    // 「新增履歷」捷徑疊在「你的履歷」那一列右邊(不放進 summary:裡面不准有按鈕),按了打開那一塊、跳到新增那一格
    RES='<div class="cfg-dw">'+RES+'<button type="button" class="cfg-add" data-cfresgo="1">＋ 新增履歷</button></div>';
    var G=[['data','你的資料',[RES,ATT,SKL,cfgDoctorHTML()]],['find','找缺與判斷',[SRC,RSK,PRF,CAT,ALS]],['apply','投遞',[FLW,APL,WNS,RPL]],['sys','Agent 與系統',[AGT,SYS]]];
    h='<nav class="cfg-jump" aria-label="跳到">'+G.map(function(g){return '<button type="button" class="cfg-jb" data-cfjump="'+g[0]+'">'+g[1]+'</button>';}).join('')+'</nav>'+
      h+G.map(grp).join('');
    // 一直黏在畫面底下,存檔狀態隨時看得到;有改動才亮起來(儲存鈕變實心),沒改動是次要按鈕加「沒有改動」
    h+='<div class="cfg-save'+(CFGDIRTY?' dirty':'')+'" id="cfg-save"><button class="cfg-b go" type="button" data-cfsave="1">'+ic('save')+' 儲存設定</button><span class="cfg-file" id="cfg-st">'+(CFGDIRTY?'● 有改動還沒存':'沒有改動')+'</span>'+
      // 放棄改動:合併公司、改用 X 這些會存設定的動作遇到沒存的改動會叫他「先存或放棄」,這裡就要有放棄那一顆
      (CFGD.conflict?'<button class="cfg-b" type="button" data-cfreload="1">重新讀取(這頁沒存的改動會丟掉)</button>'
        :'<button class="cfg-b" type="button" data-cfreload="1" id="cfg-discard"'+(CFGDIRTY?'':' hidden')+'>放棄改動</button>')+'</div>';
    $('app').innerHTML=h; autogrowAll($('app')); cfgUpdateFill(); cfgNameFields($('app')); cfgWatchViewport();
  }
  function cfgLeaveAsk(k){
    modal('<div class="rzm-box ansq-box"><h3 class="ansq-q">設定有改動還沒存</h3><div class="ansq-use">要去「'+esc(tabLabel(k))+'」之前:</div>'+
      '<div class="ansq-acts"><button class="stage-b adv" type="button" data-cfleave="save" data-cfto="'+escA(k)+'">存好再走</button>'+
      '<button class="stage-b" type="button" data-cfleave="drop" data-cfto="'+escA(k)+'">放棄改動</button>'+
      '<button class="stage-b back" type="button" data-cfleave="stay">留在這裡</button></div></div>','cfgleave',{role:'alertdialog',focus:'[data-cfleave="stay"]'});}
  document.addEventListener('click',function(e){var b=e.target.closest&&e.target.closest('[data-cfleave]'); if(!b)return;
    var how=b.getAttribute('data-cfleave'), k=b.getAttribute('data-cfto'); closeModal();
    // 存設定會重新載入看板:先記下要去的那一頁,載入回來就在那一頁
    if(how==='save')cfgSave(true).then(function(){active=k; saveView();}).catch(function(err){snack('沒存成('+err.message+'),照上面說的改好再按一次「儲存設定」');});
    else if(how==='drop'){CFGDIRTY=false; cfgLoad(function(){switchTab(k);});}});
  // 設定頁底部存檔列浮起時,游標所在欄位仍須留在可視範圍內。
  var _cfgViewportObserver=null;
  function cfgFocusBounds(){var height=window.innerHeight||document.documentElement.clientHeight, top=24, bottom=height;
    var save=$('cfg-save');
    if(save&&save.classList.contains('dirty')){var sr=save.getBoundingClientRect();
      if(sr.height&&sr.bottom>0&&sr.top<height)bottom=Math.min(bottom,sr.top-8);}
    var nav=document.querySelector('#tabs .botnav'), nr=nav&&nav.getBoundingClientRect();
    if(nr&&nr.height&&nr.top<height)bottom=Math.min(bottom,nr.top-8);
    document.documentElement.style.setProperty('--cfg-scroll-top',top+'px');
    document.documentElement.style.setProperty('--cfg-scroll-bottom',Math.max(0,height-bottom)+'px');
    return {top:top,bottom:bottom};}
  function cfgKeepFocusVisible(){if(active!=='cfg')return; var bounds=cfgFocusBounds(), el=document.activeElement;
    if(!el||!el.closest||!el.closest('#app')||el.closest('#cfg-save,.cfg-sections'))return;
    var r=el.getBoundingClientRect();
    if(r.height&&r.width&&(r.top<bounds.top||r.bottom>bounds.bottom))el.scrollIntoView({block:'nearest',inline:'nearest'});}
  function cfgWatchViewport(){
    if(typeof ResizeObserver==='function'){
      if(!_cfgViewportObserver)_cfgViewportObserver=new ResizeObserver(function(){cfgKeepFocusVisible();});
      _cfgViewportObserver.disconnect();
      document.querySelectorAll('#cfg-save,#tabs').forEach(function(el){_cfgViewportObserver.observe(el);});}
    cfgKeepFocusVisible();}
  document.addEventListener('focusin',function(){if(active==='cfg')requestAnimationFrame(cfgKeepFocusVisible);});
  window.addEventListener('resize',cfgKeepFocusVisible);
  function cfgMark(){CFGDIRTY=cfgSnap()!==CFG0; refreshBar(); var st=$('cfg-st'); if(st)st.textContent=CFGDIRTY?'● 有改動還沒存':'沒有改動';
    var sv=$('cfg-save'); if(sv)sv.classList.toggle('dirty',CFGDIRTY);
    var dc=$('cfg-discard'); if(dc)dc.hidden=!CFGDIRTY; cfgKeepFocusVisible(); maybeReloadForServerVersion();}
  function cfgSave(reload){
    // 規則寫錯(分類、標籤的關鍵字):後台照它真的會拒絕的那幾條回原因(settings_api),設定頁照著顯示,不自己先擋
    // 只送改過的:欄位表(config.FIELDS)裡跟打開時那一份不一樣的欄,和改過的文字
    var b=JSON.parse(CFG0), set={}, texts={};
    CFGD.fields.forEach(function(p){if(JSON.stringify(cfgGet(p))!==JSON.stringify(cfgGet(p,b[0])))set[p]=cfgGet(p);});
    Object.keys(CFGT).forEach(function(k){if(CFGT[k]!==b[1][k])texts[k]=CFGT[k];});
    return fetch('/api/settings',{method:'POST',headers:{'Content-Type':'application/json'},
      body:JSON.stringify({set:set,texts:texts,version:CFGD.version})}).then(function(r){return r.json().then(function(d){
        // 別處改過設定(409):存檔列多一顆「重新讀取」,他自己決定要不要丟掉這頁沒存的改動
        if(r.status===409){CFGD.conflict=true; renderCfg();}
        if(!r.ok||!d.ok)throw new Error(d.msg||('http '+r.status));
        CFGDIRTY=false; CFGD.version=d.version; CFG0=cfgSnap(); refreshBar(); maybeReloadForServerVersion();
        refreshShip();   // 換了原始檔、勾選、語言:每張卡的要寄的檔案照新的設定重拿,不用重新整理
        if(reload){snack('設定存好了,重新載入看板…'); setTimeout(function(){location.reload();},700);}
        return d;});});
  }
  // 檔已經傳上去、記進工作副本了,接著存設定。存不進去(別的地方有錯)要分開講:以前一律說「上傳失敗」,那一列也不重畫,他以為檔沒傳好
  function cfgSaveUploaded(name,okMsg){
    return cfgSave(false).then(function(){snack(okMsg); cfgLoad(renderCfg);},
      function(err){cfgMark(); renderCfg(); snack('「'+name+'」傳好了,但設定沒存成('+err.message+'),改好再按「儲存設定」');});}
  function cfgSlug(name,list,prefix){var s=String(name||'').toLowerCase().replace(/[^a-z0-9]+/g,'-').replace(/^-+|-+$/g,'').slice(0,24);
    var used={}; (list||[]).forEach(function(x){used[x.id]=1;});
    if(!s||!/^[a-z0-9]/.test(s))s=(prefix||'item')+(list.length+1);
    var base=s,i=2; while(used[s])s=base+'-'+(i++); return s;}
  document.addEventListener('input',function(e){
    if(active!=='cfg'||!CFGW)return;
    var t=e.target, k;
    if((k=t.getAttribute('data-cfa-model'))!=null){CFGW.agent.agents[+k].model=t.value; return cfgMark();}
    if((k=t.getAttribute('data-cf'))){cfgSet(k,t.value); return cfgMark();}
    if((k=t.getAttribute('data-cft'))){CFGT[k]=t.value; return cfgMark();}
    if((k=t.getAttribute('data-cfn'))){cfgSet(k,parseInt(t.value,10)||0); return cfgMark();}
    if((k=t.getAttribute('data-cfl'))){cfgSet(k,t.value.split(/[\n,]+/).map(function(x){return x.trim();}).filter(Boolean)); return cfgMark();}
    if((k=t.getAttribute('data-cfli'))){var p=k.split('|'); CFGW.board[p[0]][+p[1]][p[2]]=t.value; return cfgMark();}
  });
  document.addEventListener('change',function(e){
    if(active!=='cfg'||!CFGW)return;
    var t=e.target, k;
    var selected=e.target.closest&&e.target.closest('select[data-cf]');
    if(selected){cfgSet(selected.getAttribute('data-cf'),selected.value); cfgMark(); return;}
    if((k=t.getAttribute('data-cfb'))){cfgSet(k,t.checked); cfgMark(); return;}
    var check=e.target.closest&&e.target.closest('input[data-cfcheck]');
    if(check){cfgSet(check.getAttribute('data-cfcheck'),check.checked); cfgMark(); return;}
    // 每天自動查應徵進度:關掉 = 時間清空(程式本來就把空的當成不查);打開先給 09:00,可以改
    var rq=e.target.closest&&e.target.closest('input[data-cfreplies]');
    if(rq){cfgSet('flow.replies_at',rq.checked?(CFGW.flow.replies_at||'09:00'):''); cfgMark(); renderCfg(); return;}
    var eligible=t.closest&&t.closest('input[data-cfeligible]');
    if(eligible){
      var ep=eligible.getAttribute('data-cfeligible').split('|'), aid=ep[0], rid=ep[1];
      var a=(CFGW.resume.attachments||[]).find(function(x){return x.id===aid;});
      if(!a)return;
      var all=(CFGW.resume.resumes||[]).map(function(x){return x.id;});
      var ids=(a.resume_ids&&a.resume_ids.length)?a.resume_ids.filter(function(x){return all.indexOf(x)>=0;}):all.slice();
      ids=ids.filter(function(x){return x!==rid;});
      if(eligible.checked)ids.push(rid);
      // 空清單存下來就是「全部都搭」:取消最後一份不能變成每一份都附
      if(!ids.length){eligible.checked=true; snack('至少選一份履歷;不想附上這份附件,就取消「附上這份附件」'); return;}
      a.resume_ids=ids.length===all.length?[]:ids;
      cfgMark(); renderCfg(); return;
    }
    if((k=t.getAttribute('data-cfa-runtime'))!=null){var entry=CFGW.agent.agents[+k]; entry.runtime=t.value;
      if(entry.runtime==='command-code')entry.browser=false; cfgMark(); renderCfg(); return;}
    if((k=t.getAttribute('data-cfa-speed'))!=null){CFGW.agent.agents[+k].speed=t.value; cfgMark(); return;}
    if((k=t.getAttribute('data-cfa-effort'))!=null){CFGW.agent.agents[+k].effort=t.value; cfgMark(); return;}
    if((k=t.getAttribute('data-cflang'))!=null){var langs0=(CFGW.resume.langs||[]).slice(), ls=CFGW.resume.langs=langs0.filter(function(x){return x!==k;});
      if(t.checked)ls.push(k); else if(!ls.length){t.checked=true; ls.push(k); snack('至少要留一種語言'); return;}
      // 取消勾:那個語言的檔一起拿掉(存了才算數,可以復原)。以前檔留在設定裡、畫面上不畫,存檔被擋又找不到是哪個檔
      var taken=[];
      if(!t.checked)(CFGW.resume.resumes||[]).concat(CFGW.resume.attachments||[]).forEach(function(x){
        ['files','styles'].forEach(function(f){if(x[f]&&x[f][k]!=null){taken.push([x[f],x[f][k]]); delete x[f][k];}});});
      cfgMark(); renderCfg();
      if(taken.length)snack('拿掉了'+langName(k)+'版的 '+taken.length+' 個檔(存了才算數)',function(){
        taken.forEach(function(e){e[0][k]=e[1];}); CFGW.resume.langs=langs0; cfgMark(); renderCfg();});
      return;}
    if((k=t.getAttribute('data-cfa-browser'))!=null){CFGW.agent.agents[+k].browser=t.checked; cfgMark(); renderCfg(); return;}
    var styleInput=e.target.closest&&e.target.closest('input[data-cfstyle]');
    if(styleInput&&styleInput.files&&styleInput.files[0]){
      var sp=styleInput.getAttribute('data-cfstyle').split('|'), skind=sp[0], sid=sp[1], slang=sp[2], sf=styleInput.files[0];
      var slist=skind==='resume'?CFGW.resume.resumes:CFGW.resume.attachments;
      var srecord=(slist||[]).find(function(x){return x.id===sid;}); if(!srecord)return;
      if(!/\.css$/i.test(sf.name)){snack('樣式檔請選 CSS');return;}
      var srel='resume/'+sid+(skind==='attachment'?'-att':'')+'/'+slang+'/'+uploadName(sf.name,'.css');
      snack('上傳樣式中…');
      putFile('/api/file?path='+encodeURIComponent(srel),sf).then(function(d){
        srecord.styles=srecord.styles||{}; srecord.styles[slang]=d.path; return cfgSaveUploaded(sf.name,'PDF 樣式已存好');
      }).catch(function(err){snack('上傳失敗:'+err.message);});
      return;
    }
    var inp=e.target.closest&&e.target.closest('input[data-cfup]'); if(!inp||!inp.files||!inp.files[0])return;
    var p=inp.getAttribute('data-cfup').split('|'), kind=p[0], id=p[1], lang=p[2], f=inp.files[0];
    var list=kind==='resume'?CFGW.resume.resumes:CFGW.resume.attachments;
    var record=(list||[]).find(function(x){return x.id===id;}); if(!record)return;
    // 保留使用者原本的檔名:代投上傳給雇主的就是這個檔,以前改成「<id>-<語言>.pdf」,中文名的履歷變成 resume-2-zh.pdf 這種。
    // 每份、每個語言一個資料夾,兩個語言同名也不會互蓋。
    var rel='resume/'+id+(kind==='attachment'?'-att':'')+'/'+lang+'/'+uploadName(f.name,'.pdf');
    snack('上傳中…');
    putFile('/api/file?path='+encodeURIComponent(rel),f).then(function(d){
      record.files=record.files||{}; record.files[lang]=d.path;
      return cfgSaveUploaded(f.name,'「'+f.name+'」傳好了,也存進設定了');
    }).catch(function(err){snack('上傳失敗:'+err.message);});
  });
  // 附件那一列的摘要跟著打開那張上改的走(名字、附不附、只搭哪份):收起來看到的是改後的。排在上面兩個處理器後面,CFGW 已經改好
  function cfgAttRefresh(e){
    var d=active==='cfg'&&CFGW&&e.target.closest&&e.target.closest('details.cfg-att'); if(!d)return;
    var id=d.getAttribute('data-fold').slice('cfg:att:'.length), a=(CFGW.resume.attachments||[]).find(function(x){return String(x.id)===id;});
    if(a)d.querySelector(':scope>summary').innerHTML=cfgAttSumHTML(a,CFGW.resume.resumes||[]);}
  document.addEventListener('input',cfgAttRefresh); document.addEventListener('change',cfgAttRefresh);
  $('app').addEventListener('click',function(e){
    if(active!=='cfg'||!CFGW)return;
    var t=e.target.closest('button'); if(!t)return;
    var g;
    if((g=t.getAttribute('data-cfgo'))){cfgGo(g); return;}
    if(t.hasAttribute('data-wn-add')){
      var url=document.querySelector('[data-wn-url]'), note=document.querySelector('[data-wn-new-text]');
      if(!url||!note)return;
      cfgWebsiteNotesPost({action:'add',url:url.value,text:note.value}); return;}
    if((g=t.getAttribute('data-wn-save'))){
      var note=document.querySelector('[data-wn-text="'+g+'"]');
      if(note)cfgWebsiteNotesPost({action:'edit',id:g,text:note.value}); return;}
    if((g=t.getAttribute('data-wn-delete'))){cfgWebsiteNotesPost({action:'delete',id:g}); return;}
    if(t.hasAttribute('data-wn-reload')){CFGWNOTE=null; cfgWebsiteNotesLoad(); return;}
    if(t.hasAttribute('data-cfsave')){cfgSave(true).catch(function(err){snack('沒存成('+err.message+'),照上面說的改好再按一次「儲存設定」');}); return;}
    if(t.hasAttribute('data-cfsync')){
      var syncArgs;
      try{syncArgs=JSON.parse(t.getAttribute('data-cfsync')||'{}');}catch(_e){snack('同步資料讀不到，請重整設定');return;}
      cfgStartSync(syncArgs); return;}
    if((g=t.getAttribute('data-cfsyncreview'))){
      var review;
      try{review=JSON.parse(g);}catch(_e){snack('同步清單資料讀不到,請重整設定');return;}
      fetch('/api/settings/profile_sync_review',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(review)})
        .then(function(r){return r.json().then(function(d){if(!r.ok)throw Error(d.msg||'清單版本已更新');return d;});})
        .then(function(){return fetch('/api/settings').then(function(r){return r.json();});})
        .then(function(d){if(CFGD)CFGD.profile_status=d.profile_status||[]; renderCfg(); snack('已記下你看過這一版同步清單');})
        .catch(function(err){snack('沒有記下：'+err.message);});
      return;}
    if((g=t.getAttribute('data-cfsyncrestore'))){
      var restore;
      try{restore=JSON.parse(g);}catch(_e){snack('恢復清單資料讀不到,請重整設定');return;}
      var ids=[].slice.call(document.querySelectorAll('[data-cfsync-change]:checked')).filter(function(box){
        try{var row=JSON.parse(box.getAttribute('data-cfsync-change'));return row.platform===restore.platform&&
          row.lang===restore.lang&&row.variant===restore.variant&&row.version===restore.version;}
        catch(_e){return false;}}).map(function(box){return box.value;});
      if(!ids.length){snack('先勾選要恢復的頁面段落');return;}
      fetch('/api/run/sync',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({
        action:'restore',platform:restore.platform,lang:restore.lang,variant:restore.variant,
        version:restore.version,change_ids:ids})})
        .then(function(r){return r.json().then(function(d){if(!r.ok)throw Error(d.msg||'恢復沒有開始');return d;});})
        .then(function(d){MISC.sync=d;renderCfg();snack('恢復已在背景開始');setTimeout(syncFromServer,1000);})
        .catch(function(err){snack('恢復沒有開始：'+err.message);});
      return;}
    if(t.hasAttribute('data-cfreload')){CFGDIRTY=false; cfgLoad(renderCfg); return;}
    if(t.hasAttribute('data-cfresgo')){var rd=document.querySelector('#app details[data-fold="cfg:resumes"]'); if(rd&&!rd.open)rd.open=true;
      var rn=$('cfg-rnew'); if(rn){rn.scrollIntoView({block:'center'}); rn.focus({preventScroll:true});} return;}
    if(t.hasAttribute('data-cfagentadd')){var entries=CFGW.agent.agents, id;
      do{id='agent-'+Date.now().toString(36)+'-'+Math.floor(Math.random()*1e9).toString(36);}
      while(entries.some(function(x){return x.id===id;}));
      // 只准一個 agent 用 ego:已經有人勾了,新的就不勾
      entries.push({id:id,runtime:'codex',model:'',effort:'max',speed:'standard',browser:!entries.some(function(x){return x.browser;})});
      cfgMark(); renderCfg(); return;}
    if((g=t.getAttribute('data-cfagentdel'))!=null){if(CFGW.agent.agents.length<=1){snack('至少要留一個 agent');return;}
      var removed=CFGW.agent.agents.splice(+g,1)[0]; cfgMark(); renderCfg();
      snack('刪掉了 agent「'+removed.id+'」(存了才算數)',function(){CFGW.agent.agents.splice(+g,0,removed); cfgMark(); renderCfg();}); return;}
    if((g=t.getAttribute('data-cfagentmove'))){var move=g.split('|'), from=+move[0], to=from+(move[1]==='up'?-1:1);
      if(to<0||to>=CFGW.agent.agents.length)return;
      var moved=CFGW.agent.agents.splice(from,1)[0]; CFGW.agent.agents.splice(to,0,moved); cfgMark(); renderCfg(); return;}
    if((g=t.getAttribute('data-cfresearch-copy'))){
      var editor=document.querySelector('[data-cfresearch-editor="'+g+'"]');
      if(!editor)return;
      editor.hidden=false;
      var nameField=editor.querySelector('[data-cfresearch-name="'+g+'"]');
      if(nameField)nameField.focus();
      return;
    }
    if((g=t.getAttribute('data-cfresearch-save'))){
      var nameField=document.querySelector('[data-cfresearch-name="'+g+'"]');
      var contentField=document.querySelector('[data-cfresearch-content="'+g+'"]');
      var skillName=((nameField||{}).value||'').trim(), skillContent=((contentField||{}).value||'').trim();
      if(!skillName){snack('先寫這份做法的名稱');return;}
      if(!skillContent){snack('先寫這份做法的內容');return;}
      t.disabled=true;
      cfgSave(false).then(function(){return fetch('/api/settings/skill',{method:'POST',headers:{'Content-Type':'application/json'},
        body:JSON.stringify({name:skillName,content:skillContent,kind:'research'})});})
        .then(function(r){return r.json().then(function(d){if(!r.ok||!d.ok)throw new Error(d.msg||('http '+r.status));return d;});})
        .then(function(d){
          CFGW.research=CFGW.research||{}; CFGW.research.skills=CFGW.research.skills||{};
          CFGW.research.skills[g]=d.skill.path; CFGDIRTY=true;
          return cfgSave(false);
        })
        .then(function(){
          FOLD['cfg:research-skills']=1;
          snack('找缺與判斷的做法已存好並選用');
          cfgLoad(renderCfg);
        })
        .catch(function(err){snack('新增失敗('+err.message+'),改一下再按一次');t.disabled=false;});
      return;
    }
    if(t.hasAttribute('data-cfskilladd')){
      var sn=(($('cfg-skill-name')||{}).value||'').trim(), sc=(($('cfg-skill-content')||{}).value||'').trim();
      if(!sn){snack('先寫改履歷的規則的名稱');return;} if(!sc){snack('先寫改履歷的規則的內容');return;}
      t.disabled=true;
      cfgSave(false).then(function(){return fetch('/api/settings/skill',{method:'POST',headers:{'Content-Type':'application/json'},
        body:JSON.stringify({name:sn,content:sc})});}).then(function(r){return r.json().then(function(d){if(!r.ok||!d.ok)throw new Error(d.msg||('http '+r.status));return d;});})
        .then(function(){snack('改履歷的規則已存好，現在可以在履歷或附件上選它');cfgLoad(renderCfg);})
        .catch(function(err){snack('新增失敗('+err.message+'),改一下再按一次');t.disabled=false;});
      return;}
    if(t.hasAttribute('data-cfresadd')){var nm=($('cfg-rnew')||{}).value||''; if(!nm.trim()){snack('先寫新履歷的名稱');return;}
      var resumes=CFGW.resume.resumes||(CFGW.resume.resumes=[]), id=cfgSlug(nm,resumes,'resume');
      resumes.push({id:id,name:nm.trim(),files:{},enabled:true,when:'',skill:''}); cfgMark(); FOLD['cfg:resumes']=1; renderCfg(); return;}
    if(t.hasAttribute('data-cfattadd')){var nm=($('cfg-anew')||{}).value||''; if(!nm.trim()){snack('先寫新附件的名稱');return;}
      var attachments=CFGW.resume.attachments||(CFGW.resume.attachments=[]), aid=cfgSlug(nm,attachments,'attachment');
      attachments.push({id:aid,name:nm.trim(),files:{},enabled:true,resume_ids:[],skill:''}); cfgMark(); FOLD['cfg:attachments']=1; FOLD['cfg:att:'+aid]=1; renderCfg(); return;}
    if((g=t.getAttribute('data-cfresdel'))){
      var resumes=CFGW.resume.resumes||[], ri=resumes.findIndex(function(x){return x.id===g;}); if(ri<0)return;
      var old=resumes.splice(ri,1)[0];
      cfgMark(); renderCfg();
      snack('刪掉履歷「'+(old.name||g)+'」(存了才算數)',function(){
        resumes.splice(ri,0,old); cfgMark(); renderCfg();});
      return;}
    if((g=t.getAttribute('data-cfattdel'))){
      var attachments=CFGW.resume.attachments||[], ai=attachments.findIndex(function(x){return x.id===g;}); if(ai<0)return;
      var old=attachments.splice(ai,1)[0]; cfgMark(); renderCfg();
      snack('刪掉附件「'+(old.name||g)+'」(存了才算數)',function(){attachments.splice(ai,0,old); cfgMark(); renderCfg();}); return;}
    if((g=t.getAttribute('data-cfliadd'))){CFGW.board[g].splice(g==='categories'?Math.max(0,CFGW.board[g].length-1):CFGW.board[g].length,0,{name:'',icon:'',match:''}); cfgMark(); renderCfg(); return;}
    if((g=t.getAttribute('data-cfaliasdel'))!=null){var al2=Object.assign({},CFGW.board.company_alias||{}), was=al2[g]; delete al2[g];
      CFGW.board.company_alias=al2; cfgMark(); renderCfg();
      snack('拿掉「'+g+'」(存了才算數)',function(){CFGW.board.company_alias[g]=was; cfgMark(); renderCfg();}); return;}
    if((g=t.getAttribute('data-cflidel'))){var q2=g.split('|'); CFGW.board[q2[0]].splice(+q2[1],1); cfgMark(); renderCfg(); return;}
    if(t.hasAttribute('data-cfsuggest')){startRun('suggest',{},t); return;}
    if(t.hasAttribute('data-cfsugapply')){var sg=CFGD.suggest; CFGW.board.categories=_clone(sg.categories); CFGW.board.tags=_clone(sg.tags||[]);
      cfgMark(); renderCfg(); snack('套用了,按「儲存設定」才會生效'); return;}
    if((g=t.getAttribute('data-cfbrowser'))){
      var go=function(){t.disabled=true; t.textContent='檢查中…';
        fetch('/api/settings/browser',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({act:g})})
          .then(function(r){return r.json();}).then(function(d){snack(d.msg||(d.ok?'好了':'沒成功')); cfgLoad(renderCfg);})
          .catch(function(){snack('檢查沒完成,再試一次'); t.disabled=false; t.textContent='檢查 ego';});};
      if(CFGDIRTY)cfgSave(false).then(go).catch(function(err){snack('設定沒存成('+err.message+'),先存好再檢查');}); else go();
      return;}
    if((g=t.getAttribute('data-cfuseagent'))){
      if(CFGDIRTY){snack('設定頁有改動還沒存,先存或放棄再按'); return;}
      t.disabled=true;
      fetch('/api/settings/use_agent',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({runtime:g})})
        .then(function(r){return r.json();}).then(function(d){snack(d.msg||(d.ok?'好了':'沒成功')); cfgLoad(renderCfg);})
        .catch(function(){snack('沒成功,再試一次'); t.disabled=false;});
      return;}
    if((g=t.getAttribute('data-cfservice'))){
      fetch('/api/settings/service',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({act:g})})
        .then(function(r){return r.json();}).then(function(d){snack(d.msg||(d.ok?'好了':'沒成功')); cfgLoad(renderCfg);});
      return;}
  });
  // 「看紀錄」:派 agent 的那幾種跑到一半失敗時,使用者不用開檔案,在這裡看最近的輸出。
  function showLog(kind){
    fetch('/api/log?kind='+encodeURIComponent(kind)).then(function(r){return r.text();}).then(function(t){
      modal('<div class="rzm-box"><button class="rzm-x" type="button">'+ic('x')+' 關閉</button><pre class="log-pre">'+esc(t)+'</pre></div>','');});
  }
  document.addEventListener('click',function(e){var b=e.target.closest&&e.target.closest('[data-goneadd]');
    if(!b)return; startRun('add',{text:b.getAttribute('data-goneadd')},b);
    snack('加入中:跟貼網址一樣一律成卡,好了會出現在「新職缺」');});
  document.addEventListener('click',function(e){var b=e.target.closest&&e.target.closest('[data-addurls]');
    if(!b)return; var ta=$('add-urls'), txt=(ta&&ta.value||'').trim();
    if(!/https?:\/\//.test(txt)){snack('先貼職缺網址(http 開頭)'); if(ta)ta.focus(); return;}
    var many=txt.split(/\s+/).filter(function(u){return /^https?:\/\//.test(u);}).length;
    if(many>30){snack('一次最多貼 30 個網址,這次有 '+many+' 個,先分幾次貼'); return;}   // 字留著給他分
    startRun('add',{text:txt},b); if(ta)ta.value='';
    snack('加入中:程式抓 JD、'+AGENT+' 寫卡片摘要,好了會出現在「新職缺」');});
  document.addEventListener('click',function(e){var b=e.target.closest&&e.target.closest('[data-showlog]');
    if(b){e.preventDefault(); showLog(b.getAttribute('data-showlog'));}});
  // ---- 🎤 題目編輯:新增/改/刪一題都在網頁上做(伺服器 /api/bank,純文字進、看板格式出) ----
  // 狀態選單:貼著那顆狀態往下開,四站一列;點外面或 Esc 關掉
  function ivCloseStageMenu(){var m=$('ivstmenu'); if(m)m.remove();}
  function ivStageMenu(btn){ivCloseStageMenu();
    var it=ivItem(btn.getAttribute('data-ivstage')); if(!it)return;
    var cur=ivStage(it), has=ivScripts(it).length>0, m=document.createElement('div'); m.id='ivstmenu'; m.className='ctlmenu';
    m.innerHTML=[['todo','new'],['first','first'],['wip','wip'],['ok','final']].map(function(x){
      var dis=!has&&(x[0]==='wip'||x[0]==='ok');
      return '<button type="button" class="ctlopt'+(x[1]===cur?' on':'')+'" data-ivst-id="'+escA(it.id)+'" data-ivst-set="'+x[0]+'"'+(dis?' disabled title="還沒有逐字稿"':'')+'>'+
        '<span>'+esc(ivStageShort(x[1]))+'</span>'+(dis?'<b>先寫逐字稿</b>':'')+'</button>';}).join('');
    document.body.appendChild(m);
    var r=btn.getBoundingClientRect();
    m.style.left=Math.max(8,Math.min(r.right-m.offsetWidth,window.innerWidth-m.offsetWidth-8))+'px';
    m.style.top=(r.bottom+6)+'px';}
  document.addEventListener('keydown',function(e){if(e.key==='Escape')ivCloseStageMenu();});
  window.addEventListener('scroll',ivCloseStageMenu,{passive:true});
  // iPhone 點沒有動作的空白處不送 click,捲到底也不會有 scroll:三種選單(狀態、篩選、⋯)都在手指一碰外面時就關
  document.addEventListener('pointerdown',function(e){var t=e.target; if(!t.closest)return;
    if(!t.closest('#ivstmenu,[data-ivstage]'))ivCloseStageMenu();
    if(!t.closest('#ctlmenu,[data-ctl]'))closeMenu();
    if(!t.closest('.more-m,[data-omore]'))closeMore();},true);
  // 編輯框是從哪一場開的(IVJOB):同一個框也改這題在那一場的出處,新寫的題存了直接記進那一場。
  // IVPARENT:從「＋ 加一題追問」開的,新題預設就是那一題的追問。
  var IVJOB='', IVPARENT='', IVSHARED=false;
  var IV_EDIT_ST=[['todo','還沒答'],['first','答過第一輪'],['wip','磨合中'],['ok','定案,可以上場']];
  function ivRow(k,inner,help){var id=/ id="([^"]+)"/.exec(inner);   // 名字綁到那一格(讀屏器聚焦時唸得出來)
    return '<div class="cfg-row"><label class="cfg-k"'+(id?' for="'+id[1]+'"':'')+'>'+k+'</label>'+inner+'</div>'+(help?'<div class="cfg-help">'+help+'</div>':'');}
  // 出處三欄:在某一場裡開的編輯框才有
  function ivSrcFields(ln){ln=ln||{src:'guess',cite:'',quote:'',why:''};
    return ivRow('出處','<select class="cfg-in" id="ive-src">'+IV_SRC.map(function(s){
        return '<option value="'+s[0]+'"'+(s[0]===ln.src?' selected':'')+'>'+esc(s[1]+' · '+s[2])+'</option>';}).join('')+'</select>')+
      ivRow('出處連結','<input class="cfg-in" id="ive-cite" value="'+escA(ln.cite)+'" placeholder="面試心得 2026-06-21 https://interview.example/…">',
        '「這家考過」「別家考過」一定要附那一篇的網址,沒有出處就選「預想的」。')+
      ivRow('原文','<textarea class="cfg-in big" rows="2" id="ive-quote" placeholder="那一篇怎麼寫就貼怎麼寫">'+esc(ln.quote)+'</textarea>','人家原文怎麼問。付費牆後面看不到的,貼看得到的那段。')+
      ivRow('為什麼準備','<textarea class="cfg-in big" rows="2" id="ive-why">'+esc(ln.why)+'</textarea>','例:職缺寫了模型微調;你說這場想練溝通。');}
  function ivSrcVal(){var g=function(i){return ($(i)||{}).value||'';}; return {src:g('ive-src'),cite:g('ive-cite').trim(),quote:g('ive-quote').trim(),why:g('ive-why').trim()};}
  function ivFormHTML(f,cats){
    var cs=(cats||[]).slice(); if(f.cat&&cs.indexOf(f.cat)<0)cs.push(f.cat);
    return '<div class="rzm-box iv-edit"><button class="rzm-x" type="button">'+ic('x')+' 關閉</button>'+
      '<h3>'+(f.id?'編輯題目':IVPARENT&&ivItem(IVPARENT)?'「'+esc(ivItem(IVPARENT).t)+'」的追問':IVJOB?'在「'+esc(ivName(IVJOB))+'」寫一題新的':'新增題目')+'</h3><input type="hidden" id="ive-id" value="'+escA(f.id||'')+'"><input type="hidden" id="ive-rev" value="'+escA(String(f.rev||0))+'">'+
      ivRow('題目','<input class="cfg-in" id="ive-t" value="'+escA(f.t||'')+'" placeholder="例:請簡單自我介紹">')+
      ivRow('大類','<select class="cfg-in" id="ive-cat">'+cs.map(function(c){return '<option'+(c===f.cat?' selected':'')+'>'+esc(c)+'</option>';}).join('')+'</select>'+
        '<input class="cfg-in" id="ive-sub" value="'+escA(f.sub||'')+'" placeholder="小類(可空)">')+
      ivRow('走到哪','<select class="cfg-in" id="ive-stage">'+IV_EDIT_ST.map(function(x){return '<option value="'+x[0]+'"'+(x[0]===f.stage?' selected':'')+'>'+x[1]+'</option>';}).join('')+'</select>'+
        '<label class="ive-lim">限時(秒,0 = 不限)<input class="cfg-in num" type="number" min="0" id="ive-lim" value="'+escA(f.lim||0)+'"></label>')+
      ivRow('共有','<label class="ive-lim"><input type="checkbox" id="ive-shared"'+(f.shared||(!f.id&&IVSHARED)?' checked':'')+'> '+ic('handshake')+' 每一場面試都自動帶上這題</label>',
        '改這題會影響所有面試。某一場想講得不一樣,在那一場點「只改這場」,不用複製。追問跟著原題,不用另外勾。')+
      (IVJOB?ivSrcFields(f.id?ivLink(IVJOB,f.id):null):'')+ivParentField(f)+
      ivRow('題面','<textarea class="cfg-in big" rows="2" id="ive-ask">'+esc(f.ask||'')+'</textarea>','只寫對方怎麼問。查到的考題照原文抄;哪裡查到的寫在出處。')+
      ivRow('考點','<textarea class="cfg-in big" rows="2" id="ive-focus">'+esc(f.focus||'')+'</textarea>','對方在看什麼、答壞的樣子。')+
      ivRow('準備材料','<textarea class="cfg-in big" rows="2" id="ive-ref">'+esc(f.ref||'')+'</textarea>','答之前要先讀懂的東西:筆記、影片第幾分、原始資料。')+
      '<div class="cfg-help">逐字稿:空一行就是下一段;一行用「## 」開頭是小標(例如「## 60 秒版」「## 90 秒版」)。最上面先寫一句話版本,下一行單獨打 ---,再接完整版:看板畫成一條線,面試備忘的「一句話」就是上面那句。</div>'+
      '<textarea class="cfg-in big" rows="12" id="ive-script">'+esc(f.script||'')+'</textarea>'+
      '<div class="cfg-row end">'+(f.id?'<button class="cfg-b warn" type="button" data-ivedel="1">'+ic('trash-2')+' 刪掉這題</button>':'')+
      '<button class="cfg-b go" type="button" data-ivesave="1">'+ic('save')+' 儲存</button></div></div>';
  }
  // 追問哪一題:只能掛在不是追問的題底下(一層);自己底下有追問的題不能再當別題的追問
  function ivParentField(f){var items=(BANK&&BANK.items)||[], cur=f.id?(f.parent||''):IVPARENT;
    if(f.id&&items.some(function(x){return x.parent===f.id;}))
      return ivRow('追問哪一題','<input type="hidden" id="ive-parent" value=""><span class="cfg-help">這題底下有追問,不能再當別題的追問。</span>');
    return ivRow('追問哪一題','<select class="cfg-in" id="ive-parent"><option value="">不是追問</option>'+
      items.filter(function(x){return !x.parent&&x.id!==f.id;}).map(function(x){
        return '<option value="'+escA(x.id)+'"'+(x.id===cur?' selected':'')+'>'+esc(x.t)+'</option>';}).join('')+'</select>',
      '選了就收在那一題裡面,面試前點開那一題就看得到。');}
  function ivFormVal(){var g=function(i){return ($(i)||{}).value||'';};
    return {id:g('ive-id'),t:g('ive-t'),cat:g('ive-cat'),sub:g('ive-sub'),stage:g('ive-stage'),lim:parseInt(g('ive-lim'),10)||0,
            ask:g('ive-ask'),focus:g('ive-focus'),ref:g('ive-ref'),script:g('ive-script'),parent:g('ive-parent'),rev:g('ive-rev'),
            shared:!!($('ive-shared')||{}).checked};}
  function ivPost(body){
    return fetch('/api/bank',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(body)})
      .then(function(r){return r.json().then(function(d){if(!r.ok||!d.ok)throw new Error(d.msg||('http '+r.status));
        BANK=d.bank; D.bank=d.bank; _ivHay={}; return d;});});
  }
  // 拿掉的整份東西(d.undo)原樣放回去:題目、各場的出處、理由、這場版、追問
  function ivPutBack(d){return ivPost({op:'restore',item:d.undo});}
  function ivUndo(d){return function(){ivPutBack(d).then(renderApp).catch(function(err){snack('沒放回去:'+err.message);});};}
  var IVOFF={};   // 選題框裡取消勾選的那幾題拿掉了什麼(場+題 → 伺服器回的那一份):再勾回來就照它放回去
  // 一筆關聯照出處存:我被問過就是「被問過」,其他都是「要準備」
  function ivLinkPost(id,job,ln){return ivPost({op:'link',id:id,job:job,kind:ln.src==='me'?'asked':'prep',item:ln});}
  function ivOpenEditor(id){
    var pa=IVPARENT&&ivItem(IVPARENT);
    if(!id){modal(ivFormHTML({stage:'todo',cat:pa?pa.cat:'',sub:pa?pa.sub:''},(BANK&&BANK.cats)||['自我介紹','你這個人','職涯方向與動機','你怎麼做事','你做過的事','反問面試官','其他']),'');return;}
    fetch('/api/bank/form?id='+encodeURIComponent(id)).then(function(r){return r.json();}).then(function(d){
      if(!d.ok){snack('找不到這一題(可能剛被刪掉),重新整理再看');return;} modal(ivFormHTML(d.form,d.cats),'');});
  }
  // 這場版:只換這一場的逐字稿、題面、考點、準備材料,共有版和其他面試都不動(不用複製題目)
  function ivOpenVariant(job,id){
    fetch('/api/bank/form?id='+encodeURIComponent(id)+'&job='+encodeURIComponent(job)).then(function(r){return r.json();}).then(function(d){
      if(!d.ok){snack('找不到這一題(可能剛被刪掉),重新整理再看');return;} var f=d.form, has=!!(ivEff(job,id)||{})._ov;
      modal('<div class="rzm-box iv-edit" data-ivvbox="'+escA(job)+'" data-ivvid="'+escA(id)+'" data-ivvrev="'+escA(f.rev)+'"><button class="rzm-x" type="button">'+ic('x')+' 關閉</button>'+
        '<h3>「'+esc(ivName(job))+'」這場的版本</h3><p class="iv-sharenote"><b>'+esc(f.t)+'</b><br>只改這一場,共有版和其他面試都不動。要連其他面試一起改,關掉這裡,按「改共有版」。</p>'+
        '<div class="cfg-help">逐字稿:空一行就是下一段;一行用「## 」開頭是小標。</div>'+
        '<textarea class="cfg-in big" rows="14" id="ivv-script">'+esc(f.script||'')+'</textarea>'+
        [['題面','ask'],['考點','focus'],['準備材料','ref']].map(function(x){
          return ivRow(x[0],'<textarea class="cfg-in big" rows="2" id="ivv-'+x[1]+'">'+esc(f[x[1]]||'')+'</textarea>');}).join('')+
        '<div class="cfg-row end">'+(has?'<button class="cfg-b warn" type="button" data-ivvclr2="1">↩ 還原成共有版</button>':'')+
        '<button class="cfg-b go" type="button" data-ivvsave="1">'+ic('save')+' 存成這場版</button></div></div>','');});}
  // 一輪面試:日期、時間(可空)、怎麼面、在哪(地址或視訊連結)、備註(聯絡人、要帶什麼)
  function ivOpenRound(job,at){var r=ivRounds(job).filter(function(x){return x.at===at;})[0]||{at:'',how:'現場',where:'',note:''};
    modal('<div class="rzm-box iv-edit" data-ivrbox="'+escA(job)+'" data-ivrold="'+escA(r.at)+'"><button class="rzm-x" type="button">'+ic('x')+' 關閉</button>'+
      '<h3>'+(r.at?'改':'記')+'「'+esc(ivName(job))+'」的面試時間</h3>'+
      ivRow('日期','<input class="cfg-in" type="date" id="ivr-date" value="'+escA(r.at.slice(0,10))+'">')+
      ivRow('時間','<input class="cfg-in" type="time" id="ivr-time" value="'+escA(r.at.slice(11,16))+'">')+
      ivRow('怎麼面','<select class="cfg-in" id="ivr-how">'+IV_HOWS.map(function(h){return '<option'+(h===r.how?' selected':'')+'>'+esc(h)+'</option>';}).join('')+'</select>')+
      ivRow('在哪','<input class="cfg-in" id="ivr-where" value="'+escA(r.where)+'" placeholder="地址,或視訊連結">')+
      ivRow('備註','<input class="cfg-in" id="ivr-note" value="'+escA(r.note)+'" placeholder="聯絡人、要帶什麼">')+
      '<div class="cfg-row end">'+(r.at?'<button class="cfg-b warn" type="button" data-ivrdel="1">'+ic('trash-2')+' 刪掉這一輪</button>':'')+
      '<button class="cfg-b go" type="button" data-ivrsave="1">'+ic('save')+' 儲存</button></div></div>','');}
  // 面試備忘:先在這裡預覽排好的 PDF,滿意再下載。排版要幾秒(會寫進資料夾、開瀏覽器,所以是 POST),排好才給看、給下載
  function ivOpenSheet(job){var nm=ivName(job);
    // 手機的瀏覽器不能把 PDF 嵌在框裡看(只剩一片灰),直接給大按鈕,用手機自己的 PDF 檢視器開
    var phone=window.matchMedia&&window.matchMedia('(max-width:800px),(pointer:coarse)').matches;
    modal('<div class="rzm-box iv-edit" style="width:min(1080px,96vw);max-width:none"><button class="rzm-x" type="button">'+ic('x')+' 關閉</button>'+
      '<h3>「'+esc(nm)+'」的面試資料</h3><p class="iv-sharenote">依序:自己的履歷、平台履歷、附件、面試備忘。</p>'+
      '<div id="ivsheet-body"><p class="iv-empty">排版中,幾秒鐘…</p></div></div>','');
    var box=document.getElementById('ivsheet-body');
    fetch('/api/iv/pack',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({job:job})})
      .then(function(r){return r.json().catch(function(){return {};}).then(function(d){
        if(!r.ok||!d.id)throw new Error(d.msg||('伺服器回應 '+r.status));return d.id;});})
      .then(function(id){if(!box.isConnected)return;
        var u='/api/iv/pack/'+encodeURIComponent(id);
        var dl='<a class="cfg-b go" href="'+escA(u)+'" download="'+escA(nm)+'-面試資料.pdf">'+ic('download')+' 下載 PDF</a>'+
          '<a class="cfg-b'+(phone?' go':'')+'" href="'+escA(u)+'" target="_blank" rel="noopener">↗ 開啟 PDF</a>';
        box.innerHTML=phone?'<p class="iv-empty">按「開啟 PDF」,用手機自己的 PDF 檢視器看。</p><div class="cfg-row">'+dl+'</div>'
          :'<div class="cfg-row">'+dl+'</div><iframe src="'+escA(u)+'#toolbar=0&navpanes=0&view=FitH" title="面試資料預覽" class="iv-sheet-frame"></iframe>';})
      .catch(function(e){if(box.isConnected)box.innerHTML='<p class="iv-empty iv-sheet-err">'+esc(e.message)+'</p>';});}
  document.addEventListener('click',function(e){
    // 點題目那一行的狀態:跳出四站讓他直接改(不用開編輯框)
    var sg=e.target.closest&&e.target.closest('[data-ivstage]');
    if(sg){e.preventDefault(); e.stopPropagation(); ivStageMenu(sg); return;}
    var so=e.target.closest&&e.target.closest('#ivstmenu [data-ivst-set]');
    if(so){var sid=so.getAttribute('data-ivst-id'), sk=so.getAttribute('data-ivst-set'), sit=ivItem(sid), before=sit?ivStage(sit):'';
      var back={new:'todo',first:'first',wip:'wip',final:'ok'};
      ivCloseStageMenu();
      ivPost({op:'stage',id:sid,kind:sk}).then(function(){renderApp();
        snack('改成「'+ivStageShort({todo:'new',first:'first',wip:'wip',ok:'final'}[sk])+'」',function(){ivPost({op:'stage',id:sid,kind:back[before]}).then(renderApp);});})
        .catch(function(err){snack(err.message);});
      return;}
    if(!(e.target.closest&&e.target.closest('#ivstmenu')))ivCloseStageMenu();
    var vw=e.target.closest&&e.target.closest('[data-ivview]');
    if(vw){ivSetView(vw.getAttribute('data-ivview'),''); renderApp(); window.scrollTo(0,0); return;}
    var op=e.target.closest&&e.target.closest('[data-ivopen]');
    if(op){closeModal(); ivSetView('iv',op.getAttribute('data-ivopen')); renderApp(); window.scrollTo(0,0); return;}
    var pk=e.target.closest&&e.target.closest('[data-ivpick]');
    if(pk){ivOpenPicker(pk.getAttribute('data-ivpick')); return;}
    var ln=e.target.closest&&e.target.closest('[data-ivlink]');
    if(ln){var lid=ln.getAttribute('data-ivlink'), ljob=ln.getAttribute('data-ivjob');
      ln.disabled=true;
      // 拿掉給一個復原:按錯了一鍵放回去(出處照舊)
      ivPost({op:'link',id:lid,job:ljob,kind:null}).then(function(d){renderApp(); snack('從這場拿掉了',ivUndo(d));})
        .catch(function(err){ln.disabled=false; snack('沒存成('+err.message+'),再按一次');});
      return;}
    var sh=e.target.closest&&e.target.closest('[data-ivsheet]');
    if(sh){ivOpenSheet(sh.getAttribute('data-ivsheet')); return;}
    var rd=e.target.closest&&e.target.closest('[data-ivround]');
    if(rd){ivOpenRound(rd.getAttribute('data-ivround'),rd.getAttribute('data-ivat')); return;}
    var rs=e.target.closest&&e.target.closest('[data-ivrsave],[data-ivrdel]');
    if(rs){var rb=rs.closest('.rzm-box'), rjob=rb.getAttribute('data-ivrbox'), rold=rb.getAttribute('data-ivrold');
      var g=function(i){return ($(i)||{}).value||'';};
      if(rs.hasAttribute('data-ivrdel')){var gone=ivRounds(rjob).filter(function(x){return x.at===rold;})[0];
        ivPost({op:'round',job:rjob,kind:null,item:{old_at:rold}}).then(function(){closeModal(); renderApp();
          snack('刪掉這一輪了',function(){ivPost({op:'round',job:rjob,kind:'set',item:gone}).then(renderApp).catch(function(err){snack('沒放回去:'+err.message);});});}).catch(function(err){snack('沒刪成:'+err.message);});
        return;}
      if(!g('ivr-date')){snack('先選日期');return;}
      ivPost({op:'round',job:rjob,kind:'set',item:{at:g('ivr-date')+(g('ivr-time')?'T'+g('ivr-time'):''),how:g('ivr-how'),
          where:g('ivr-where'),note:g('ivr-note'),old_at:rold}})
        .then(function(){closeModal(); renderApp(); snack('面試時間記好了');}).catch(function(err){snack('沒存成:'+err.message);});
      return;}
    var shb=e.target.closest&&e.target.closest('[data-ivshare]');
    if(shb){var sid=shb.getAttribute('data-ivshare'), to=shb.getAttribute('data-ivshareto')==='1'; shb.disabled=true;
      ivPost({op:'share',id:sid,kind:to}).then(function(){renderApp();
        snack(to?'設成共有了,每一場都會帶上':'取消共有了',function(){ivPost({op:'share',id:sid,kind:!to}).then(renderApp);});})
        .catch(function(err){shb.disabled=false; snack('沒存成('+err.message+'),再按一次');});
      return;}
    if(e.target.closest&&e.target.closest('[data-ivshpick]')){ivOpenSharePicker(); return;}
    var vr=e.target.closest&&e.target.closest('[data-ivvar]');
    if(vr){ivOpenVariant(vr.getAttribute('data-ivjob'),vr.getAttribute('data-ivvar')); return;}
    var vc=e.target.closest&&e.target.closest('[data-ivvarclr],[data-ivvclr2]');
    if(vc){var vb=vc.closest('[data-ivvbox]'), vjob=vb?vb.getAttribute('data-ivvbox'):vc.getAttribute('data-ivjob'), vid=vb?vb.getAttribute('data-ivvid'):vc.getAttribute('data-ivvarclr');
      ivPost({op:'variant',id:vid,job:vjob,kind:null}).then(function(d){closeModal(); renderApp(); snack('還原成共有版了',ivUndo(d));})
        .catch(function(err){snack('沒還原成:'+err.message);});
      return;}
    var vs=e.target.closest&&e.target.closest('[data-ivvsave]');
    if(vs){var vbx=vs.closest('[data-ivvbox]'), g2=function(i){return ($(i)||{}).value||'';};
      if(!g2('ivv-script').trim()){snack('逐字稿不能空白;想用共有版就按「還原成共有版」');return;}
      ivPost({op:'variant',id:vbx.getAttribute('data-ivvid'),job:vbx.getAttribute('data-ivvbox'),kind:true,item:{rev:vbx.getAttribute('data-ivvrev'),script:g2('ivv-script'),focus:g2('ivv-focus'),ask:g2('ivv-ask'),ref:g2('ivv-ref')}})
        .then(function(){closeModal(); renderApp(); snack('存好了,只有這場是這個版本');}).catch(function(err){snack('沒存成:'+err.message);});
      return;}
    var t=e.target.closest&&e.target.closest('[data-ivnew],[data-ivedit],[data-ivkid],[data-ivesave],[data-ivedel]'); if(!t)return;
    var tj=function(a){a=t.getAttribute(a)||''; return jobOf(a)?a:'';};
    if(t.hasAttribute('data-ivnew')){IVJOB=tj('data-ivnew'); IVPARENT=''; IVSHARED=t.hasAttribute('data-ivnewshared'); ivOpenEditor('');IVSHARED=false;return;}
    if(t.hasAttribute('data-ivkid')){e.preventDefault(); IVJOB=tj('data-ivjob'); IVPARENT=t.getAttribute('data-ivkid'); ivOpenEditor('');return;}
    if(t.hasAttribute('data-ivedit')){e.preventDefault(); IVJOB=tj('data-ivjob'); IVPARENT=''; IVSHARED=false; ivOpenEditor(t.getAttribute('data-ivedit'));return;}
    var f=ivFormVal();
    if(t.hasAttribute('data-ivesave')){
      if(!f.t.trim()){snack('先寫題目');return;}
      // 在某一場裡開的框:出處在同一個框裡改;新寫的題直接放進這場(不然存完它跑去題庫裡,他又找不到)
      var job=IVJOB, lnf=job?ivSrcVal():null, before={}; ((BANK&&BANK.items)||[]).forEach(function(x){before[x.id]=1;});
      if(lnf&&(lnf.src==='this'||lnf.src==='other')&&!lnf.cite){snack('查到的考題要附出處連結;沒有出處就選「預想的」');return;}
      ivPost({op:'put',item:f}).then(function(d){
        var qid=f.id||((d.bank.items||[]).filter(function(x){return !before[x.id];})[0]||{}).id;
        // 題目已經存進去了:框裡換成存好的 id 和 rev,出處被擋改好再按儲存,才不會多一題或被當成舊版本擋下
        var sv=ivItem(qid); if($('ive-id'))$('ive-id').value=qid||''; if(sv&&$('ive-rev'))$('ive-rev').value=String(sv.rev||0);
        return job&&qid?ivLinkPost(qid,job,lnf):d;})
        .then(function(){closeModal(); renderApp(); snack((job&&!f.id?'存好了,放進這場':'存好了')+
          (!f.id&&f.script.trim()&&!/^\s*(-{3,}|──────)\s*$/m.test(f.script)?'。這題還沒有一句話版本,可以再編輯補在最上面':''));}).catch(function(err){snack('沒存成('+err.message+'),改好再按一次儲存');});
      return;}
    if(t.hasAttribute('data-ivedel')){
      ivPost({op:'del',id:f.id}).then(function(d){closeModal(); renderApp(); snack('刪掉了「'+f.t+'」',ivUndo(d));})
        .catch(function(err){snack('沒刪成:'+err.message);});
      return;}
  });
  // 從題庫加題的勾選框、搜尋框(在彈出框裡)
  document.addEventListener('change',function(e){var cb=e.target.closest&&e.target.closest('[data-ivpkq]'); if(!cb)return;
    var bx=cb.closest('[data-ivpkjob]'), job=bx.getAttribute('data-ivpkjob'), id=cb.getAttribute('data-ivpkq'), on=cb.checked, key=job+' '+id, off=on&&IVOFF[key];
    cb.disabled=true; delete IVOFF[key];
    // 原題帶著它的追問一起進出這一場;不想帶的那幾題再各自取消
    (off?ivPutBack(off):ivPost({op:'link',id:id,job:job,kind:on?'prep':null,item:{kids:true}})).then(function(d){if(!on)IVOFF[key]=d;
      cb.disabled=false; renderApp();
      bx.querySelectorAll('[data-ivpkq]:not(:disabled)').forEach(function(x){x.checked=!!ivLink(job,x.getAttribute('data-ivpkq'));});})
      .catch(function(err){cb.disabled=false; cb.checked=!on; snack('沒存成('+err.message+'),再按一次');});});
  document.addEventListener('change',function(e){var cb=e.target.closest&&e.target.closest('[data-ivshq]'); if(!cb)return;
    var id=cb.getAttribute('data-ivshq'), on=cb.checked; cb.disabled=true;
    ivPost({op:'share',id:id,kind:on}).then(function(){cb.disabled=false; renderApp();})
      .catch(function(err){cb.disabled=false; cb.checked=!on; snack('沒存成('+err.message+'),再按一次');});});
  document.addEventListener('input',function(e){if(e.target.id!=='ivsh-q')return; $('ivsh-list').innerHTML=ivSharePickHTML(e.target.value);});
  document.addEventListener('input',function(e){if(e.target.id!=='ivpk-q')return;
    var box=e.target.closest('[data-ivpkjob]'); $('ivpk-list').innerHTML=ivPickListHTML(box.getAttribute('data-ivpkjob'),e.target.value);});
  // 全新的資料夾(沒有職缺、也還沒設履歷):直接落在設定頁,先把履歷、硬規則設好
  if(!jobs.length&&!RESUMES.length)active='cfg';
  rvRestore();
  renderAll();
  // 三條 bar 上的「📝 prompt」先把第一頁抓好放著:他點開就有,不會頓一下才出來。
  pvWarm(['find:deep','prep','apply:fill']);
  // 把上次看到的位置捲回去(哪個分頁/哪一類已經在載入時吃進去了)。
  // 等一拍讓卡片先定位,不然會捲到錯的地方。
  if(_restoreY>2){ if($('q')&&searchQuery)$('q').value=searchQuery;
    setTimeout(function(){
      var max=Math.max(0,document.documentElement.scrollHeight-window.innerHeight);
      window.scrollTo(0,Math.min(_restoreY,max));   // 公司收起來後頁面變矮,不要捲過頭
    },60); }
})();
