/**
 * AnkiBiotic - Client Runtime Script
 * Dynamic Responsive Heatmap, Period Navigation (Year/Month/Week),
 * Inactive Days Visibility, Floating Tooltips, Live Stats Animation,
 * Bilingual Support, and Interactive Day Details Modal.
 */

(function() {
    'use strict';

    // Safe pycmd wrapper
    function cmd(command) {
        try {
            if (typeof pycmd !== 'undefined') {
                pycmd(command);
            }
        } catch(e) {
            console.warn('[AnkiBiotic] pycmd error:', e);
        }
    }

    // Floating tooltip
    var tooltip = null;
    function ensureTooltip() {
        if (!tooltip) {
            tooltip = document.createElement('div');
            tooltip.className = 'ab-tooltip';
            document.body.appendChild(tooltip);
        }
        return tooltip;
    }

    function showTooltip(x, y, text) {
        var t = ensureTooltip();
        t.textContent = text;
        t.style.display = 'block';
        var margin = 12;
        var tx = x - margin - 140;
        var ty = y - 36;
        if (tx < 10) tx = x + margin;
        if (ty < 0) ty = y + margin;
        t.style.left = tx + 'px';
        t.style.top = ty + 'px';
    }

    function hideTooltip() {
        if (tooltip) tooltip.style.display = 'none';
    }

    // Locale & Translations (dynamic across all 11 supported languages)
    var LOC = window.ANKIBIOTIC_LOCALE || {};
    var currentLang = LOC.lang || window.ANKIBIOTIC_LANG || 'en';
    var isAr = (currentLang === 'ar');

    var MONTHS = (LOC.months_short && LOC.months_short.length === 12) ? LOC.months_short : [
        'Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun',
        'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'
    ];
    var MONTHS_FULL = (LOC.months_full && LOC.months_full.length === 12) ? LOC.months_full : MONTHS;

    var WEEKDAYS_SUN = (LOC.weekdays_sun && LOC.weekdays_sun.length === 7) ? LOC.weekdays_sun : [
        'Sun', 'Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat'
    ];
    var WEEKDAYS_SHORT_SUN = (LOC.weekdays_short_sun && LOC.weekdays_short_sun.length === 7) ? LOC.weekdays_short_sun : WEEKDAYS_SUN;

    var LEVEL_TAGS = (LOC.hm_levels && LOC.hm_levels.length === 5) ? LOC.hm_levels : [
        'No reviews',
        'Light (1-15)',
        'Moderate (16-45)',
        'High (46-100)',
        'Exceptional (+100)'
    ];
    var REVIEW_UNIT = LOC.hm_review_unit || ' reviews';

    // Calendar Events & Categories Runtime Cache
    var currentEventsByDate = {};

    function decorateCellWithEvents(cell, dateStr, eventsSettings) {
        var dayEvents = currentEventsByDate[dateStr];
        if (!dayEvents || dayEvents.length === 0) return '';
        var primary = dayEvents[0];
        cell.classList.add('has-event');
        cell.style.setProperty('--event-color', primary.category.color);

        if (eventsSettings.show_border !== false) {
            cell.classList.add('with-border');
            if (eventsSettings.pulse_border !== false) {
                cell.classList.add('with-pulse');
            }
        }

        if (eventsSettings.show_emoji !== false && primary.category.emoji) {
            var badge = document.createElement('span');
            badge.className = 'hm-cell-event-badge';
            badge.textContent = primary.category.emoji;
            cell.appendChild(badge);
        }

        var eventTitles = dayEvents.map(function(ev) {
            return (ev.category.emoji || '📌') + ' ' + ev.title + ' (' + (ev.category.name || '') + ')';
        }).join(' • ');

        return ' • 📌 ' + eventTitles;
    }

    function rotateWeekArray(arr, shift) {
        var out = [];
        for (var i = 0; i < 7; i++) {
            out.push(arr[(i + shift) % 7]);
        }
        return out;
    }

    function getWeekdaysConfig(startOfWeek) {
        if (startOfWeek === 'saturday') {
            return {
                list: rotateWeekArray(WEEKDAYS_SUN, 6),
                shortList: rotateWeekArray(WEEKDAYS_SHORT_SUN, 6),
                toIndex: function(jsDay) { return (jsDay + 1) % 7; }
            };
        } else if (startOfWeek === 'monday') {
            return {
                list: rotateWeekArray(WEEKDAYS_SUN, 1),
                shortList: rotateWeekArray(WEEKDAYS_SHORT_SUN, 1),
                toIndex: function(jsDay) { return (jsDay + 6) % 7; }
            };
        }
        return {
            list: WEEKDAYS_SUN,
            shortList: WEEKDAYS_SHORT_SUN,
            toIndex: function(jsDay) { return jsDay; }
        };
    }

    // Helper: format Date object to YYYY-MM-DD in local time
    function toISODate(d) {
        var y = d.getFullYear();
        var m = String(d.getMonth() + 1).padStart(2, '0');
        var day = String(d.getDate()).padStart(2, '0');
        return y + '-' + m + '-' + day;
    }

    // Helper: format date for display according to locale
    function formatDisplayDate(dateStr) {
        var parts = dateStr.split('-');
        var day = parseInt(parts[2], 10);
        var m = parseInt(parts[1], 10) - 1;
        var mName = MONTHS_FULL[m] || MONTHS[m] || '';
        if (LOC.hm_date_order === 'dmy') {
            return day + ' ' + mName;
        }
        return mName + ' ' + day;
    }

    window.AnkiBiotic = {
        viewMode: 'year',
        offset: 0, // 0 = current period, -1 = previous, -2 = older, etc.

        init: function() {
            var data = window.ANKIBIOTIC_HEATMAP_DATA;
            if (data && data.default_view) {
                this.viewMode = data.default_view;
            }
            this.bindEvents();
            var self = this;
            document.querySelectorAll('.heatmap-nav-btn').forEach(function(b) {
                b.classList.toggle('active', b.getAttribute('data-view') === self.viewMode);
            });
            this.renderHeatmap();
            this.animateStats();
            this.initBadgesState();
            this.initDashboardScroll();
            this.initKeyboardShortcuts();

            // Dynamic fluid resizing on window resize (debounced & safe)
            var lastResizeWidth = window.innerWidth;
            function handleResize() {
                var curW = window.innerWidth;
                if (Math.abs(curW - lastResizeWidth) < 12) return;
                lastResizeWidth = curW;
                clearTimeout(self._resizeTimer);
                self._resizeTimer = setTimeout(function() {
                    self.renderHeatmap();
                }, 80);
            }
            window.addEventListener('resize', handleResize);
        },

        initDashboardScroll: function() {
            var dash = document.querySelector('.ankibiotic-dashboard');
            var app = document.getElementById('ankibiotic-app');
            var topBtn = document.getElementById('ab-scroll-top-btn');
            if (!dash || !topBtn) return;
            var updateBtn = function() {
                var scrolled = (dash.scrollTop > 140) || (app && app.scrollTop > 140);
                topBtn.style.display = scrolled ? 'flex' : 'none';
            };
            dash.addEventListener('scroll', updateBtn, { passive: true });
            if (app) app.addEventListener('scroll', updateBtn, { passive: true });
            updateBtn();
        },

        scrollDashboardTop: function() {
            var dash = document.querySelector('.ankibiotic-dashboard');
            var app = document.getElementById('ankibiotic-app');
            if (dash) dash.scrollTo({ top: 0, behavior: 'smooth' });
            if (app) app.scrollTo({ top: 0, behavior: 'smooth' });
        },

        bindEvents: function() {
            var self = this;

            // View buttons (أسبوع / شهر / سنة كاملة)
            document.querySelectorAll('.heatmap-nav-btn').forEach(function(btn) {
                btn.addEventListener('click', function() {
                    document.querySelectorAll('.heatmap-nav-btn').forEach(function(b) {
                        b.classList.remove('active');
                    });
                    btn.classList.add('active');
                    self.setHeatmapView(btn.getAttribute('data-view'));
                });
            });

            // Arrow buttons: Previous (<) and Next (>)
            var prevBtn = document.getElementById('hm-prev-btn');
            if (prevBtn) {
                prevBtn.addEventListener('click', function() {
                    self.navigate(-1);
                });
            }

            var nextBtn = document.getElementById('hm-next-btn');
            if (nextBtn) {
                nextBtn.addEventListener('click', function() {
                    self.navigate(1);
                });
            }

            // Today button (العودة لليوم)
            var todayBtn = document.getElementById('hm-today-btn');
            if (todayBtn) {
                todayBtn.addEventListener('click', function() {
                    self.resetToToday();
                });
            }

            // Delegated Heatmap Matrix Events (Memory optimized for 4GB RAM)
            var matrixEl = document.getElementById('ankibiotic-heatmap-matrix');
            if (matrixEl) {
                matrixEl.addEventListener('mouseover', function(e) {
                    var cell = e.target.closest('.hm-cell');
                    if (cell) {
                        var tt = cell.getAttribute('data-tooltip');
                        if (tt) showTooltip(e.clientX, e.clientY, tt);
                    }
                });
                matrixEl.addEventListener('mousemove', function(e) {
                    var cell = e.target.closest('.hm-cell');
                    if (cell) {
                        var tt = cell.getAttribute('data-tooltip');
                        if (tt) showTooltip(e.clientX, e.clientY, tt);
                    }
                });
                matrixEl.addEventListener('mouseout', function(e) {
                    var cell = e.target.closest('.hm-cell');
                    if (cell) hideTooltip();
                });
                matrixEl.addEventListener('click', function(e) {
                    var cell = e.target.closest('.hm-cell');
                    if (cell) {
                        document.querySelectorAll('.hm-cell.cell-targeted').forEach(function(c) {
                            c.classList.remove('cell-targeted');
                        });
                        cell.classList.add('cell-targeted');
                        var dateStr = cell.getAttribute('data-date');
                        if (dateStr && self._currentDaysMap && self._currentDaysMap[dateStr]) {
                            self.openDayModal(self._currentDaysMap[dateStr]);
                        }
                    }
                });
            }
        },

        setHeatmapView: function(view) {
            this.viewMode = view;
            this.offset = 0; // reset offset when switching view mode
            document.querySelectorAll('.heatmap-nav-btn').forEach(function(b) {
                b.classList.toggle('active', b.getAttribute('data-view') === view);
            });
            this.renderHeatmap();
        },

        navigate: function(delta) {
            var newOffset = this.offset + delta;
            // Do not allow navigating into the future
            if (newOffset > 0) return;
            this.offset = newOffset;
            this.renderHeatmap();
        },

        resetToToday: function() {
            this.offset = 0;
            this.renderHeatmap();
        },

        returnToToday: function() {
            this.resetToToday();
        },

        // ── Day Details Modal ──
        openDayModal: function(item) {
            hideTooltip();
            var modal = document.getElementById('ankibiotic-day-modal');
            if (!modal) return;

            var titleEl = document.getElementById('hm-modal-date-title');
            var countEl = document.getElementById('hm-modal-count-val');
            var tagEl = document.getElementById('hm-modal-level-tag');
            var descEl = document.getElementById('hm-modal-desc');
            var btnEl = document.getElementById('hm-modal-browse-btn');

            var fullDateStr = item.date;
            var parts = item.date.split('-');
            var dayName = item.dayName || '';

            if (titleEl) {
                titleEl.textContent = dayName + ' • ' + formatDisplayDate(fullDateStr) + ' ' + parts[0];
            }
            if (countEl) {
                countEl.textContent = item.count;
            }
            if (tagEl) {
                tagEl.textContent = LEVEL_TAGS[item.level] || '';
                tagEl.setAttribute('data-level', item.level);
            }
            if (descEl) {
                if (item.count > 0) {
                    var revTmpl = LOC.hm_modal_reviewed_desc || 'You successfully reviewed {count} cards on this day.';
                    descEl.textContent = revTmpl.replace('{count}', item.count);
                } else {
                    descEl.textContent = LOC.hm_modal_empty_desc || 'No review activity was recorded on this date.';
                }
            }
            if (btnEl) {
                btnEl.onclick = function() {
                    cmd('ankibiotic_search_date:' + item.date);
                    modal.style.display = 'none';
                };
            }

            // Events & Reminders for this date
            var addEvBtn = document.getElementById('hm-modal-add-event-btn');
            var eventsListEl = document.getElementById('hm-modal-events-list');

            if (addEvBtn) {
                addEvBtn.onclick = function() {
                    modal.style.display = 'none';
                    cmd('ab_add_event:' + item.date);
                };
            }

            if (eventsListEl) {
                eventsListEl.innerHTML = '';
                var dayEvents = currentEventsByDate[item.date] || [];
                if (dayEvents.length > 0) {
                    dayEvents.forEach(function(ev) {
                        var card = document.createElement('div');
                        card.className = 'hm-event-card';

                        var info = document.createElement('div');
                        info.className = 'hm-event-card-info';

                        var topRow = document.createElement('div');
                        topRow.className = 'hm-event-card-top';

                        var pill = document.createElement('span');
                        pill.className = 'hm-event-badge-pill';
                        pill.style.backgroundColor = ev.category.color;
                        pill.textContent = (ev.category.emoji || '📌') + ' ' + (ev.category.name || '');

                        var titleSpan = document.createElement('span');
                        titleSpan.className = 'hm-event-card-title';
                        titleSpan.textContent = ev.title;

                        topRow.appendChild(pill);
                        topRow.appendChild(titleSpan);
                        info.appendChild(topRow);

                        if (ev.notes) {
                            var notesDiv = document.createElement('div');
                            notesDiv.className = 'hm-event-card-notes';
                            notesDiv.textContent = ev.notes;
                            info.appendChild(notesDiv);
                        }

                        var actions = document.createElement('div');
                        actions.className = 'hm-event-card-actions';

                        var btnEdit = document.createElement('button');
                        btnEdit.className = 'hm-event-btn-action';
                        btnEdit.type = 'button';
                        btnEdit.title = LOC.hm_edit_event || 'Edit Event';
                        btnEdit.textContent = '✏️';
                        btnEdit.onclick = function(e) {
                            e.stopPropagation();
                            modal.style.display = 'none';
                            cmd('ab_edit_event:' + ev.id);
                        };

                        var btnDel = document.createElement('button');
                        btnDel.className = 'hm-event-btn-action';
                        btnDel.type = 'button';
                        btnDel.title = LOC.hm_delete_event || 'Delete Event';
                        btnDel.textContent = '🗑️';
                        btnDel.onclick = function(e) {
                            e.stopPropagation();
                            modal.style.display = 'none';
                            cmd('ab_delete_event:' + ev.id);
                        };

                        actions.appendChild(btnEdit);
                        actions.appendChild(btnDel);

                        card.appendChild(info);
                        card.appendChild(actions);
                        eventsListEl.appendChild(card);
                    });
                } else {
                    var noEv = document.createElement('div');
                    noEv.className = 'hm-no-events-hint';
                    noEv.textContent = LOC.hm_no_events || 'No exams or reminders scheduled for this date.';
                    eventsListEl.appendChild(noEv);
                }
            }

            modal.style.display = 'flex';
        },

        closeDayModal: function() {
            var modal = document.getElementById('ankibiotic-day-modal');
            if (modal) {
                modal.style.display = 'none';
            }
        },

        renderHeatmap: function() {
            var matrixEl = document.getElementById('ankibiotic-heatmap-matrix');
            var monthRowEl = document.getElementById('ankibiotic-month-row');
            if (!matrixEl || !window.ANKIBIOTIC_HEATMAP_DATA) return;

            var data = window.ANKIBIOTIC_HEATMAP_DATA;
            var calendar = data.calendar || {};
            var todayStr = data.today || toISODate(new Date());

            var startOfWeekCfg = (data && data.start_of_week) || 'sunday';
            var weekConfig = getWeekdaysConfig(startOfWeekCfg);
            var WEEKDAYS_LIST = weekConfig.list;

            // Build currentEventsByDate map
            currentEventsByDate = {};
            var catMap = {};
            (data.categories || []).forEach(function(c) { catMap[c.id] = c; });
            (data.events || []).forEach(function(ev) {
                if (!currentEventsByDate[ev.date]) currentEventsByDate[ev.date] = [];
                var cat = catMap[ev.category_id] || { id: 'default', name: 'عام', color: '#e9b872', emoji: '📌' };
                currentEventsByDate[ev.date].push({
                    id: ev.id,
                    date: ev.date,
                    title: ev.title,
                    notes: ev.notes || '',
                    category: cat
                });
            });
            var eventsSettings = data.events_settings || { show_border: true, show_emoji: true, pulse_border: true };

            var todayParts = todayStr.split('-').map(Number);
            var today = new Date(todayParts[0], todayParts[1] - 1, todayParts[2]);

            var daysToRender = [];
            this._currentDaysMap = {};
            var periodLabelText = '';

            var isLite = document.body.classList.contains('ab-lite-mode') || document.documentElement.classList.contains('ab-lite-mode') || (data && data.lite_mode);
            var yearWeeks = (this.viewMode === 'year' && isLite) ? 26 : 52;
            var yearDays = yearWeeks * 7;

            // 1. Calculate Date Range based on viewMode and offset
            if (this.viewMode === 'year') {
                var endDate = new Date(today.getTime() + (this.offset * yearDays * 86400000));
                var startDate = new Date(endDate.getTime() - (yearDays * 86400000));

                var weekLabelStr = yearWeeks + (LOC.hm_weeks_unit || ' Weeks');
                if (this.offset === 0) {
                    periodLabelText = '(' + today.getFullYear() + ' • ' + weekLabelStr + ')';
                } else {
                    var yr = endDate.getFullYear();
                    var yrStr = (LOC.hm_year_label || 'Year {year}').replace('{year}', yr);
                    periodLabelText = '(' + yrStr + ' • ' + weekLabelStr + ')';
                }

                var curr = new Date(startDate);
                while (curr <= endDate) {
                    var ds = toISODate(curr);
                    var cnt = calendar[ds] || 0;
                    var lvl = 0;
                    if (cnt > 0) {
                        if (cnt <= 15) lvl = 1;
                        else if (cnt <= 45) lvl = 2;
                        else if (cnt <= 100) lvl = 3;
                        else lvl = 4;
                    }
                    var wdIdx = weekConfig.toIndex(curr.getDay());
                    var dayItem = {
                        date: ds,
                        count: cnt,
                        level: lvl,
                        weekday: wdIdx,
                        dayName: weekConfig.list[wdIdx]
                    };
                    daysToRender.push(dayItem);
                    this._currentDaysMap[ds] = dayItem;
                    curr.setDate(curr.getDate() + 1);
                }

            } else if (this.viewMode === 'month') {
                // Month view: 1st of month to end of month
                var targetMonth = new Date(today.getFullYear(), today.getMonth() + this.offset, 1);
                var yr2 = targetMonth.getFullYear();
                var mo2 = targetMonth.getMonth();
                var lastDayOfMonth = new Date(yr2, mo2 + 1, 0).getDate();

                periodLabelText = '(' + MONTHS[mo2] + ' ' + yr2 + ')';

                for (var dayNum = 1; dayNum <= lastDayOfMonth; dayNum++) {
                    var dObj = new Date(yr2, mo2, dayNum);
                    var ds2 = toISODate(dObj);
                    var cnt2 = calendar[ds2] || 0;
                    var lvl2 = 0;
                    if (cnt2 > 0) {
                        if (cnt2 <= 15) lvl2 = 1;
                        else if (cnt2 <= 45) lvl2 = 2;
                        else if (cnt2 <= 100) lvl2 = 3;
                        else lvl2 = 4;
                    }
                    var wdIdx2 = weekConfig.toIndex(dObj.getDay());
                    var dayItem2 = {
                        date: ds2,
                        count: cnt2,
                        level: lvl2,
                        weekday: wdIdx2,
                        dayName: weekConfig.list[wdIdx2],
                        dayNum: dayNum
                    };
                    daysToRender.push(dayItem2);
                    this._currentDaysMap[ds2] = dayItem2;
                }

            } else if (this.viewMode === 'week') {
                // Week view: 7 days
                var endWeek = new Date(today.getTime() + (this.offset * 7 * 86400000));
                var startWeek = new Date(endWeek.getTime() - (6 * 86400000));

                periodLabelText = '(' + formatDisplayDate(toISODate(startWeek)) + ' - ' + formatDisplayDate(toISODate(endWeek)) + ')';

                var currW = new Date(startWeek);
                while (currW <= endWeek) {
                    var ds3 = toISODate(currW);
                    var cnt3 = calendar[ds3] || 0;
                    var lvl3 = 0;
                    if (cnt3 > 0) {
                        if (cnt3 <= 15) lvl3 = 1;
                        else if (cnt3 <= 45) lvl3 = 2;
                        else if (cnt3 <= 100) lvl3 = 3;
                        else lvl3 = 4;
                    }
                    var wdIdx3 = weekConfig.toIndex(currW.getDay());
                    var dayItem3 = {
                        date: ds3,
                        count: cnt3,
                        level: lvl3,
                        weekday: wdIdx3,
                        dayName: weekConfig.list[wdIdx3]
                    };
                    daysToRender.push(dayItem3);
                    this._currentDaysMap[ds3] = dayItem3;
                    currW.setDate(currW.getDate() + 1);
                }
            }

            // Update Period Label
            var pLabelEl = document.getElementById('ankibiotic-period-label');
            if (pLabelEl) pLabelEl.textContent = periodLabelText;

            // Update Total Reviews for rendered period
            var totalPeriodRevs = daysToRender.reduce(function(sum, d) { return sum + d.count; }, 0);
            var totalEl = document.getElementById('hm-total-period-revs');
            if (totalEl) totalEl.textContent = totalPeriodRevs;

            // Update Navigation Arrows State
            var nextBtn = document.getElementById('hm-next-btn');
            if (nextBtn) {
                if (this.offset >= 0) {
                    nextBtn.classList.add('disabled');
                    nextBtn.disabled = true;
                } else {
                    nextBtn.classList.remove('disabled');
                    nextBtn.disabled = false;
                }
            }

            // Update "Return to Today" button visibility
            var todayBtn = document.getElementById('hm-today-btn');
            if (todayBtn) {
                todayBtn.style.display = (this.offset !== 0) ? 'inline-block' : 'none';
            }

            // Clear containers
            matrixEl.innerHTML = '';
            if (monthRowEl) {
                monthRowEl.innerHTML = '';
                monthRowEl.style.display = 'grid';
            }

            var self = this;

            // ── Render Views ──
            if (this.viewMode === 'year') {
                // Year View: 7 rows x N columns
                var firstDay = daysToRender[0];
                var padStart = firstDay ? firstDay.weekday : 0;
                var paddedCells = [];
                for (var p = 0; p < padStart; p++) {
                    paddedCells.push(null);
                }
                for (var i = 0; i < daysToRender.length; i++) {
                    paddedCells.push(daysToRender[i]);
                }
                while (paddedCells.length % 7 !== 0) {
                    paddedCells.push(null);
                }

                var totalCols = Math.ceil(paddedCells.length / 7);

                // Dynamically calculate responsive cell size based on available container width
                var scrollEl = document.getElementById('ankibiotic-heatmap-scroll');
                var containerWidth = 0;
                if (scrollEl) {
                    containerWidth = scrollEl.clientWidth;
                    if (!containerWidth) {
                        var rect = scrollEl.getBoundingClientRect();
                        containerWidth = rect.width;
                    }
                }
                if (!containerWidth) {
                    containerWidth = window.innerWidth > 900 ? (window.innerWidth - 360) : (window.innerWidth - 40);
                }

                // Available horizontal space inside container (subtract internal padding)
                var netWidth = Math.max(320, containerWidth - 16);

                // Gap size adapts to screen: 2px on narrow screens, 3px on standard/wide screens
                var gap = (netWidth < 800) ? 2 : 3;

                // Compute optimal square cell size
                var rawCellSize = Math.floor((netWidth - ((totalCols - 1) * gap)) / totalCols);
                // Clamp between 10px (minimum readable on small laptops) and 18px (ideal maximum on wide/4K monitors)
                var cellSize = Math.max(10, Math.min(18, rawCellSize || 14));
                var cellRadius = Math.max(2, Math.round(cellSize * 0.22));

                var colsDef = 'repeat(' + totalCols + ', ' + cellSize + 'px)';
                var gapDef = gap + 'px';

                // Build month labels
                if (monthRowEl) {
                    monthRowEl.style.display = 'grid';
                    monthRowEl.style.gridAutoFlow = 'column';
                    monthRowEl.style.gridTemplateColumns = colsDef;
                    monthRowEl.style.gap = gapDef;
                    monthRowEl.style.width = 'max-content';
                    monthRowEl.style.margin = '0 auto 6px auto';

                    var monthHeaders = new Array(totalCols).fill('');
                    var prevMonth = -1;
                    var lastLabelCol = -99;

                    for (var colIdx = 0; colIdx < totalCols; colIdx++) {
                        for (var r = 0; r < 7; r++) {
                            var dItem = paddedCells[colIdx * 7 + r];
                            if (dItem && dItem.date) {
                                var mInt = parseInt(dItem.date.split('-')[1], 10) - 1;
                                if (mInt !== prevMonth && (colIdx - lastLabelCol >= 3)) {
                                    monthHeaders[colIdx] = MONTHS[mInt];
                                    prevMonth = mInt;
                                    lastLabelCol = colIdx;
                                    break;
                                }
                            }
                        }
                    }

                    for (var c = 0; c < totalCols; c++) {
                        var labelSpan = document.createElement('div');
                        labelSpan.className = 'hm-month-label';
                        labelSpan.textContent = monthHeaders[c] || '';
                        monthRowEl.appendChild(labelSpan);
                    }
                }

                // Render Year Matrix - 100% Symmetrical Squares in 7-Row Columns
                matrixEl.className = 'heatmap-matrix mode-year';
                matrixEl.style.display = 'grid';
                matrixEl.style.gridAutoFlow = 'column';
                matrixEl.style.gridTemplateColumns = colsDef;
                matrixEl.style.gridTemplateRows = 'repeat(7, ' + cellSize + 'px)';
                matrixEl.style.gap = gapDef;
                matrixEl.style.width = 'max-content';
                matrixEl.style.margin = '0 auto';
                matrixEl.style.setProperty('--hm-cell-size', cellSize + 'px');
                matrixEl.style.setProperty('--hm-cell-radius', cellRadius + 'px');

                var yearFragment = document.createDocumentFragment();
                paddedCells.forEach(function(cellData) {
                    var cell = document.createElement('div');
                    cell.style.width = cellSize + 'px';
                    cell.style.height = cellSize + 'px';
                    cell.style.borderRadius = cellRadius + 'px';

                    if (!cellData) {
                        cell.className = 'hm-cell-empty';
                    } else {
                        cell.className = 'hm-cell';
                        cell.setAttribute('data-level', cellData.level);
                        cell.setAttribute('data-date', cellData.date);
                        var evTooltip = decorateCellWithEvents(cell, cellData.date, eventsSettings);
                        var unit = REVIEW_UNIT;
                        var dayTitle = cellData.dayName + ' • ' + cellData.date + ' • ' + cellData.count + unit + evTooltip;
                        cell.setAttribute('data-tooltip', dayTitle);
                    }
                    yearFragment.appendChild(cell);
                });
                matrixEl.appendChild(yearFragment);

            } else if (this.viewMode === 'month') {
                // Month View: 7 columns of neat small squares matching Year view
                var monthCellSize = window.innerWidth < 600 ? 24 : 28;
                var monthGap = 4;
                var monthRadius = Math.max(3, Math.round(monthCellSize * 0.18));
                var monthColsDef = 'repeat(7, ' + monthCellSize + 'px)';
                var monthGapDef = monthGap + 'px';

                if (monthRowEl) {
                    monthRowEl.style.display = 'grid';
                    monthRowEl.style.gridTemplateColumns = monthColsDef;
                    monthRowEl.style.gridAutoFlow = 'row';
                    monthRowEl.style.gap = monthGapDef;
                    monthRowEl.style.width = 'max-content';
                    monthRowEl.style.margin = '0 auto 6px auto';
                    var sList = weekConfig.shortList || WEEKDAYS_LIST;
                    for (var wdi = 0; wdi < 7; wdi++) {
                        var wdHeader = document.createElement('div');
                        wdHeader.className = 'hm-month-label text-center';
                        wdHeader.style.width = monthCellSize + 'px';
                        wdHeader.textContent = sList[wdi];
                        monthRowEl.appendChild(wdHeader);
                    }
                }

                matrixEl.className = 'heatmap-matrix mode-month';
                matrixEl.style.display = 'grid';
                matrixEl.style.gridTemplateColumns = monthColsDef;
                matrixEl.style.gridAutoFlow = 'row';
                matrixEl.style.gap = monthGapDef;
                matrixEl.style.width = 'max-content';
                matrixEl.style.margin = '0 auto';
                matrixEl.style.setProperty('--hm-month-cell-size', monthCellSize + 'px');
                matrixEl.style.setProperty('--hm-month-cell-radius', monthRadius + 'px');

                var monthFragment = document.createDocumentFragment();
                var firstMonthDay = daysToRender[0];
                var startWd = firstMonthDay ? firstMonthDay.weekday : 0;
                for (var pad = 0; pad < startWd; pad++) {
                    var emptyDiv = document.createElement('div');
                    emptyDiv.className = 'hm-cell-empty';
                    emptyDiv.style.width = monthCellSize + 'px';
                    emptyDiv.style.height = monthCellSize + 'px';
                    monthFragment.appendChild(emptyDiv);
                }

                daysToRender.forEach(function(dm) {
                    var cellM = document.createElement('div');
                    cellM.className = 'hm-cell';
                    cellM.setAttribute('data-level', dm.level);
                    cellM.setAttribute('data-date', dm.date);
                    cellM.style.width = monthCellSize + 'px';
                    cellM.style.height = monthCellSize + 'px';
                    cellM.style.borderRadius = monthRadius + 'px';
                    cellM.innerHTML = '<span class="hm-day-number">' + dm.dayNum + '</span>';
                    var evTooltipM = decorateCellWithEvents(cellM, dm.date, eventsSettings);
                    var unit = REVIEW_UNIT;
                    var dayTitle = dm.dayName + ' • ' + dm.date + ' • ' + dm.count + unit + evTooltipM;
                    cellM.setAttribute('data-tooltip', dayTitle);
                    monthFragment.appendChild(cellM);
                });

                // Pad end of month so all rows have exactly 7 cells
                var totalMonthCells = startWd + daysToRender.length;
                var padEnd = (7 - (totalMonthCells % 7)) % 7;
                for (var pe = 0; pe < padEnd; pe++) {
                    var emptyEndDiv = document.createElement('div');
                    emptyEndDiv.className = 'hm-cell-empty';
                    emptyEndDiv.style.width = monthCellSize + 'px';
                    emptyEndDiv.style.height = monthCellSize + 'px';
                    monthFragment.appendChild(emptyEndDiv);
                }
                matrixEl.appendChild(monthFragment);

            } else if (this.viewMode === 'week') {
                // Week View: 7 cards across the width
                if (monthRowEl) monthRowEl.style.display = 'none';

                matrixEl.className = 'heatmap-matrix mode-week';
                matrixEl.style.display = 'grid';
                matrixEl.style.gridTemplateColumns = 'repeat(7, minmax(0, 1fr))';
                matrixEl.style.gridAutoFlow = 'row';
                matrixEl.style.width = '100%';
                matrixEl.style.gap = '8px';

                var weekFragment = document.createDocumentFragment();
                daysToRender.forEach(function(dw) {
                    var cellW = document.createElement('div');
                    cellW.className = 'hm-cell hm-cell-week';
                    cellW.setAttribute('data-level', dw.level);
                    cellW.setAttribute('data-date', dw.date);
                    var unit = REVIEW_UNIT;
                    cellW.innerHTML = '<span class="hm-week-dayname">' + dw.dayName + '</span>' +
                                      '<span class="hm-week-date">' + formatDisplayDate(dw.date) + '</span>' +
                                      '<span class="hm-week-count">' + dw.count + unit + '</span>';
                    var evTooltipW = decorateCellWithEvents(cellW, dw.date, eventsSettings);
                    var dayTitle = dw.dayName + ' • ' + dw.date + ' • ' + dw.count + unit + evTooltipW;
                    cellW.setAttribute('data-tooltip', dayTitle);
                    weekFragment.appendChild(cellW);
                });
                matrixEl.appendChild(weekFragment);
            }

            // In Year view, auto-scroll to current week if on current period and overflow exists
            if (this.viewMode === 'year' && this.offset === 0) {
                var scrollEl = document.getElementById('ankibiotic-heatmap-scroll');
                if (scrollEl && scrollEl.scrollWidth > scrollEl.clientWidth) {
                    setTimeout(function() {
                        scrollEl.scrollLeft = scrollEl.scrollWidth;
                    }, 40);
                }
            }
        },

        animateStats: function() {
            var isLite = document.body.classList.contains('ab-lite-mode') || document.documentElement.classList.contains('ab-lite-mode');
            if (isLite) {
                document.querySelectorAll('.stat-card').forEach(function(el) {
                    el.style.opacity = '1';
                    el.style.transform = 'none';
                });
                return;
            }
            document.querySelectorAll('.stat-card').forEach(function(el, idx) {
                el.style.opacity = '0';
                el.style.transform = 'translateY(10px)';
                setTimeout(function() {
                    el.style.transition = 'opacity 0.4s ease, transform 0.4s ease';
                    el.style.opacity = '1';
                    el.style.transform = 'translateY(0)';
                }, 80 + idx * 60);
            });
        },

        toggleBadges: function() {
            var card = document.getElementById('ankibiotic-badges-card');
            if (!card) return;
            var isCollapsed = card.classList.contains('collapsed');
            if (isCollapsed) {
                card.classList.remove('collapsed');
                try { localStorage.setItem('ankibiotic_badges_collapsed', 'false'); } catch(e) {}
            } else {
                card.classList.add('collapsed');
                try { localStorage.setItem('ankibiotic_badges_collapsed', 'true'); } catch(e) {}
            }
        },

        initBadgesState: function() {
            var card = document.getElementById('ankibiotic-badges-card');
            if (!card) return;
            try {
                var saved = localStorage.getItem('ankibiotic_badges_collapsed');
                if (saved === 'true') {
                    card.classList.add('collapsed');
                } else if (saved === 'false') {
                    card.classList.remove('collapsed');
                }
            } catch(e) {}
        },

        // ── Smooth In-Place Deck Toggle (No page refresh, 60fps) ──
        toggleDeck: function(btn, deckId) {
            if (!btn) return;
            var row = btn.closest('.deck-row');
            if (!row) return;

            var treeEl = document.getElementById('ankibiotic-deck-tree');
            var subTree = row.nextElementSibling;
            if (!subTree || !subTree.classList.contains('deck-sub-tree')) {
                if (treeEl) {
                    subTree = treeEl.querySelector('.deck-sub-tree[data-parent="' + deckId + '"]');
                }
            }
            if (!subTree) return;

            var isCollapsed = btn.classList.contains('collapsed');
            if (isCollapsed) {
                btn.classList.remove('collapsed');
                btn.classList.add('expanded');
                subTree.style.display = 'block';
            } else {
                btn.classList.remove('expanded');
                btn.classList.add('collapsed');
                subTree.style.display = 'none';
            }

            cmd('ab_toggle_silent:' + deckId);
        },

        expandAllDecks: function() {
            var treeEl = document.getElementById('ankibiotic-deck-tree');
            if (!treeEl) return;
            treeEl.querySelectorAll('.deck-sub-tree').forEach(function(st) {
                st.style.display = 'block';
            });
            treeEl.querySelectorAll('.deck-toggle').forEach(function(btn) {
                btn.classList.remove('collapsed');
                btn.classList.add('expanded');
            });
            cmd('ab_expand_all_silent');
        },

        collapseAllDecks: function() {
            var treeEl = document.getElementById('ankibiotic-deck-tree');
            if (!treeEl) return;
            treeEl.querySelectorAll('.deck-sub-tree').forEach(function(st) {
                st.style.display = 'none';
            });
            treeEl.querySelectorAll('.deck-toggle').forEach(function(btn) {
                btn.classList.remove('expanded');
                btn.classList.add('collapsed');
            });
            cmd('ab_collapse_all_silent');
        },

        // ── Instant Client-Side Deck Search / Filter ──
        filterDecks: function(query) {
            var self = this;
            clearTimeout(this._filterTimer);
            this._filterTimer = setTimeout(function() {
                self._applyDeckFilter(query);
            }, 30);
        },

        _applyDeckFilter: function(query) {
            query = (query || '').trim().toLowerCase();
            var treeEl = document.getElementById('ankibiotic-deck-tree');
            if (!treeEl) return;

            var rows = treeEl.querySelectorAll('.deck-row');
            var subTrees = treeEl.querySelectorAll('.deck-sub-tree');
            var clearBtn = document.getElementById('deck-search-clear');
            var noResultsEl = document.getElementById('deck-search-no-results');

            if (clearBtn) clearBtn.style.display = query ? 'inline-flex' : 'none';

            if (!query) {
                rows.forEach(function(row) {
                    row.style.display = '';
                    row.classList.remove('search-matched');
                });
                subTrees.forEach(function(st) {
                    var parentId = st.getAttribute('data-parent');
                    var toggle = treeEl.querySelector('.deck-toggle[data-deck-id="' + parentId + '"]');
                    if (toggle && toggle.classList.contains('collapsed')) {
                        st.style.display = 'none';
                    } else {
                        st.style.display = 'block';
                    }
                });
                if (noResultsEl) noResultsEl.style.display = 'none';
                return;
            }

            var matchCount = 0;
            rows.forEach(function(r) {
                r.style.display = 'none';
                r.classList.remove('search-matched');
            });
            subTrees.forEach(function(st) {
                st.style.display = 'none';
            });

            rows.forEach(function(row) {
                var name = (row.getAttribute('data-deck-name') || '').toLowerCase();
                if (name.indexOf(query) !== -1) {
                    matchCount++;
                    row.style.display = '';
                    row.classList.add('search-matched');

                    // Show all ancestor branches so hierarchy is clear
                    var p = row.parentElement;
                    while (p && p !== treeEl) {
                        if (p.classList.contains('deck-sub-tree')) {
                            p.style.display = 'block';
                            var parentId = p.getAttribute('data-parent');
                            if (parentId) {
                                var parentRow = treeEl.querySelector('.deck-row[data-deck-id="' + parentId + '"]');
                                if (parentRow) parentRow.style.display = '';
                            }
                        }
                        p = p.parentElement;
                    }
                }
            });

            if (noResultsEl) {
                noResultsEl.style.display = (matchCount === 0) ? 'block' : 'none';
            }
        },

        clearDeckSearch: function() {
            var searchInput = document.getElementById('ankibiotic-deck-search');
            if (searchInput) {
                searchInput.value = '';
            }
            this._applyDeckFilter('');
        },

        // ── Keyboard Shortcuts (Fast Navigation & Native Anki Harmony) ──
        initKeyboardShortcuts: function() {
            var self = this;
            if (window.ANKIBIOTIC_ENABLE_SHORTCUTS === false) {
                return;
            }
            window.addEventListener('keydown', function(e) {
                var tag = (e.target && e.target.tagName) ? e.target.tagName.toUpperCase() : '';
                var isInput = (tag === 'INPUT' || tag === 'TEXTAREA' || (e.target && e.target.isContentEditable));

                if (e.key === 'Escape' || e.keyCode === 27 || e.code === 'Escape') {
                    var sInput = document.getElementById('ankibiotic-deck-search');
                    if (sInput && document.activeElement === sInput) {
                        self.clearDeckSearch();
                        sInput.blur();
                        return;
                    }
                    var modal = document.getElementById('ankibiotic-day-modal');
                    if (modal && modal.style.display !== 'none') {
                        self.closeDayModal();
                        return;
                    }
                }

                if (isInput || e.altKey) return;

                // Support both physical code and key character (works on Arabic & English layouts)
                var k = (e.key || '').toLowerCase();
                var code = e.code || '';

                if ((e.ctrlKey || e.metaKey) && (k === 'p' || code === 'KeyP')) {
                    e.preventDefault();
                    cmd('openAnkiBioticSettings');
                    return;
                }
                if (e.ctrlKey || e.metaKey) return;

                if (e.key === '/' || code === 'Slash' || k === 'f' || code === 'KeyF' || k === 'ب') {
                    var searchEl = document.getElementById('ankibiotic-deck-search');
                    if (searchEl) {
                        e.preventDefault();
                        searchEl.focus();
                        searchEl.select();
                    }
                } else if (k === 'w' || code === 'KeyW' || k === 'ص') {
                    self.setHeatmapView('week');
                } else if (k === 'm' || code === 'KeyM' || k === 'ة') {
                    self.setHeatmapView('month');
                } else if (k === 'y' || code === 'KeyY' || k === 'غ') {
                    self.setHeatmapView('year');
                } else if (k === 't' || code === 'KeyT' || k === 'ف') {
                    self.resetToToday();
                } else if (k === 's' || code === 'KeyS' || k === 'س') {
                    // Study deck (Native Anki standard shortcut)
                    var targetRow = document.querySelector('.deck-row.has-due') || document.querySelector('.deck-row');
                    if (targetRow) {
                        var did = targetRow.getAttribute('data-deck-id');
                        if (did) {
                            e.preventDefault();
                            cmd('open:' + did);
                        }
                    }
                } else if (k === ',' || code === 'Comma' || k === 'و') {
                    // Comma opens Settings
                    e.preventDefault();
                    cmd('openAnkiBioticSettings');
                } else if (k === 'a' || code === 'KeyA' || k === 'ش') {
                    cmd('add');
                } else if (k === 'b' || code === 'KeyB' || k === 'لا') {
                    cmd('browse');
                }
            });
        },

        // ── Locate & Focus Specific Date on Heatmap Calendar ──
        locateDateOnHeatmap: function(dateStr) {
            if (!dateStr) return;
            var self = this;
            var parts = dateStr.split('-');
            var targetYear = parseInt(parts[0], 10);
            var nowYear = new Date().getFullYear();

            // If not in year view or looking at different period, align heatmap
            if (this.viewMode !== 'year' || this.offset !== (targetYear - nowYear)) {
                this.viewMode = 'year';
                this.offset = targetYear - nowYear;
                document.querySelectorAll('.heatmap-nav-btn').forEach(function(b) {
                    b.classList.toggle('active', b.getAttribute('data-view') === 'year');
                });
                this.renderHeatmap();
            }

            var matrixEl = document.getElementById('ankibiotic-heatmap-matrix');
            var cell = matrixEl ? matrixEl.querySelector('.hm-cell[data-date="' + dateStr + '"]') : null;

            if (cell) {
                document.querySelectorAll('.hm-cell.cell-targeted').forEach(function(c) {
                    c.classList.remove('cell-targeted');
                });
                cell.classList.add('cell-targeted');

                var hmScroll = document.getElementById('ankibiotic-heatmap-scroll');
                if (hmScroll) {
                    var cellLeft = cell.offsetLeft;
                    hmScroll.scrollTo({
                        left: Math.max(0, cellLeft - (hmScroll.clientWidth / 2) + (cell.clientWidth / 2)),
                        behavior: 'smooth'
                    });
                }

                cell.scrollIntoView({ behavior: 'smooth', block: 'center' });

                setTimeout(function() {
                    if (self._currentDaysMap && self._currentDaysMap[dateStr]) {
                        self.openDayModal(self._currentDaysMap[dateStr]);
                    }
                }, 300);
            } else {
                var dayItem = (self._currentDaysMap && self._currentDaysMap[dateStr]) ? self._currentDaysMap[dateStr] : {
                    date: dateStr,
                    count: 0,
                    level: 0,
                    dayName: ''
                };
                self.openDayModal(dayItem);
            }
        }
    };

    // Initialize AnkiBiotic client script
    AnkiBiotic.init();

})();
