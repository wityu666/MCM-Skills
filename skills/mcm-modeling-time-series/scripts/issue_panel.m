function out=issue_panel(years,values,releases,ids,t,h,k,start,bounds,pointLimit,pooling)
%ISSUE_PANEL Shared vintage calendar. NaN means missing, never an observed zero.
% Values may include scheduled but not-yet-published years and later rows.
if nargin<10, pointLimit=[]; end
if nargin<11, pooling='repeatability'; end
validateattributes(years,{'double'},{'real','finite','integer','vector','nonempty'});
validateattributes(values,{'double'},{'real','2d','nonempty'});
validateattributes(releases,{'double'},{'real','vector','numel',numel(years)});
for v={t,h,k,start}
    validateattributes(v{1},{'double'},{'real','finite','integer','scalar','>',-2^53,'<',2^53});
end
yrs=years(:)'; cols=releases(:)';
if isstring(ids), ids=cellstr(ids); end
if ~iscell(ids) || ~all(cellfun(@ischar,ids(:))) || ~isvector(ids) || any(cellfun(@(s) isempty(strtrim(s)),ids)) || ...
        numel(unique(ids))~=numel(ids) || size(values,1)~=numel(ids) || size(values,2)~=numel(yrs)
    error('issue_panel:keys','Align distinct string IDs, columns and release years.');
end
if any(diff(yrs)~=1) || any(abs(yrs)>=2^53) || ~any(yrs==t) || h<1 || k<10 || start>t || abs(t+h)>=2^53
    error('issue_panel:clock','Check all integer dates and lengths.');
end
j=find(yrs==t,1); published=cols(1:j);
known=values(:,1:j);
if any(isinf(published) | published~=fix(published) & ~isnan(published) | ...
        abs(published)>=2^53 | published<yrs(1:j)) || any(any(~isnan(known(:,isnan(published)))))
    error('issue_panel:release','Invalid or absent publication time.');
end
while j>=1 && ~isnan(cols(j)) && cols(j)>t, j=j-1; end
first=j-k+1;
out=struct('status','UNAVAILABLE','reason','','origin',t,'horizon',h,'first_target',t+1,...
    'last_target',t+h,'units',{ids(:)},'eligible',{{}},'missing',{{}},'history_start',[],...
    'available_through',[],'latest_release',[],'delay',[],'forecast',[]);
if first<1, out.reason='SHORT_HISTORY'; return; end
if yrs(first)<start, out.reason='SCOPE_BREAK'; return; end
if any(isnan(cols(first:j)) | cols(first:j)>t)
    out.reason='PUBLICATION_GAP'; return;
end
out.history_start=yrs(first); out.available_through=yrs(j); out.latest_release=max(cols(first:j));
out.delay=t-yrs(j);
Z=values(:,first:j); ok=~any(isnan(Z),2); keys=ids(:);
out.eligible=keys(ok); out.missing=keys(~ok);
if sum(ok)<2, out.reason='NO_PEERS'; return; end
out.forecast=panel_reversion(Z(ok,:),h,bounds,out.delay,pointLimit,pooling);
out.status='ISSUED';
end
