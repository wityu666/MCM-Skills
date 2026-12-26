function out = event_alerts(rows, horizon, cutoff, cooldown, cap)
% Score a preselected threshold on one split. See references/event-alerts.md.
% Rows = [group, origin, p, firstHitOrNaN, observedUntil, terminalFlag].
validateattributes(rows,{'double'},{'real','2d','ncols',6,'nonempty'});
validateattributes(horizon,{'numeric'},{'real','finite','scalar','integer','positive'});
validateattributes(cutoff,{'numeric'},{'real','finite','scalar','>=',0,'<=',1});
validateattributes(cooldown,{'numeric'},{'real','finite','scalar','integer','positive'});
validateattributes(cap,{'numeric'},{'real','finite','scalar','integer','nonnegative'});
horizon = double(horizon); cooldown = double(cooldown); cap = double(cap);
rows = sortrows(rows,[1 2]);
ids = rows(:,1); at = rows(:,2); p = rows(:,3);
ev = rows(:,4); last = rows(:,5); terminal = rows(:,6);
pos = ~isnan(ev);
typed = [ids;at;ev(pos);last];
assert(all(isfinite(typed) & typed >= 0 & typed == fix(typed) & typed <= flintmax), ...
    'Indices and clocks must be nonnegative exact integers.');
assert(all(isfinite(p) & p >= 0 & p <= 1) && all(terminal==0 | terminal==1), ...
    'Invalid probability or end flag.');
assert(all(last>=at) && all(ev(pos)>at(pos) & ev(pos)<=last(pos) & ev(pos)-at(pos)<=horizon), ...
    'Invalid follow-up or hit time.');
assert(~any(diff(ids)==0 & diff(at)==0),'Duplicate group and time.');
scorable = pos | terminal==1 | last-at>=horizon;
starts = [1;find(diff(ids)~=0)+1;length(ids)+1];
ng = length(starts)-1;
alarms = false(size(at));
brier = NaN(ng,1);
for g = 1:ng
    ix = starts(g):starts(g+1)-1;
    endings = unique(last(ix(terminal(ix)==1)));
    if ~isempty(endings)
        assert(isscalar(endings) && all(at(ix)<endings) && all(last(ix)<=endings), ...
            'Inconsistent group ending.');
    end
    % No future labels in this decision loop, even when follow-up is missing.
    prev = -Inf; used = 0;
    for i = ix
        if used<cap && at(i)-prev>=cooldown && p(i)>=cutoff
            alarms(i) = true; prev = at(i); used = used+1;
        end
    end
    keep = ix(scorable(ix));
    if ~isempty(keep)
        brier(g) = mean((p(keep)-double(pos(keep))).^2);
    end
end
a = sum(alarms & scorable);
n = size(unique([ids(pos),ev(pos)],'rows'),1);
m = find(alarms & pos);
[~,first] = unique([ids(m),ev(m)],'rows','first');
h = numel(first); j = m(sort(first));
ok = ~isnan(brier);
out = struct('groups',ng,'origins',size(rows,1),'scored_origins',sum(scorable), ...
    'censored_origins',sum(~scorable),'issued',sum(alarms), ...
    'unscored_alerts',sum(alarms & ~scorable),'scored_alerts',a, ...
    'eligible_events',n,'hits',h,'false_alarms',a-h,'duplicate_alerts',numel(m)-h, ...
    'missed',n-h,'cutoff',cutoff,'precision',ratio(h,a),'recall',ratio(h,n), ...
    'f1',ratio(2*h,a+n),'lead_times',ev(j)-at(j),'scored_groups',sum(ok), ...
    'macro_brier',ratio(sum(brier(ok)),sum(ok)));
end

function r = ratio(a,b)
if b==0, r = NaN; else, r = a/b; end
end
