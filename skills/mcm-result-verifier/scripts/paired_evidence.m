function r=paired_evidence(data,locked_at,test_reused)
%PAIRED_EVIDENCE Deterministic part of a paired comparison, with integer keys.
% Rows: key, unit, origin, available, target, role (0 validation/1 test),
% nonnegative baseline loss, nonnegative candidate loss. Times on same clock.
    narginchk(3,3);
    if ~isa(data,'double') || ~ismatrix(data) || size(data,2)~=8 || ...
            ~isreal(data) || any(~isfinite(data(:))) || ...
            ~islogical(test_reused) || ~isscalar(test_reused) || ...
            ~isa(locked_at,'double') || ~isscalar(locked_at) || ~isreal(locked_at) || ...
            ~isfinite(locked_at) || locked_at~=fix(locked_at) || abs(locked_at)>=flintmax
        error('compare:input','Invalid data, clock or reuse flag.');
    end
    t=data(:,1:6);
    if any(t(:)~=fix(t(:)) | abs(t(:))>=flintmax) || ...
            numel(unique(t(:,1)))~=size(data,1) || any(~ismember(t(:,6),[0 1])) || ...
            any(data(:,7)<0 | data(:,8)<0) || any(t(:,4)>t(:,3) | t(:,3)>=t(:,5))
        error('compare:pair','Use unique rows with valid losses and release times.');
    end
    test=data(:,6)==1;
    if any(t(test,3)<locked_at) || any(t(~test,5)>locked_at) || ...
            ~isempty(intersect(t(test,2),t(~test,2)))
        error('compare:split','Invalid lock or grouping.');
    end
    r=struct('test',summary_rows(data(test,:)),'validation',summary_rows(data(~test,:)),...
        'test_reused',test_reused,'locked_at',locked_at,'status','LOCKED_COMPARISON');
    if ~any(test)
        r.status='NO_TEST_ROWS';
    elseif test_reused
        r.status='DESCRIPTIVE_ONLY';
    end
end
function r=summary_rows(x)
    if isempty(x), r=[]; return; end
    [u,~,i]=unique(x(:,2));
    gain=x(:,7)-x(:,8);
    g=accumarray(i,gain,[],@mean);
    r=struct('rows',numel(gain),'units',numel(u),'baseline',mean(x(:,7)),...
        'candidate',mean(x(:,8)),'row_gain',mean(gain),'unit_gain',mean(g),...
        'worst_gain',min(g),'improved',sum(g>0),'tied',sum(g==0),'worse',sum(g<0),...
        'by_unit',[u accumarray(i,1) accumarray(i,x(:,7),[],@mean) accumarray(i,x(:,8),[],@mean) g]);
    if any(~isfinite([r.baseline r.candidate r.row_gain r.unit_gain])) || any(~isfinite(r.by_unit(:)))
        error('compare:scale','Rescale loss units.');
    end
end
