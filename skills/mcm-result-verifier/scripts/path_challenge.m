function out = path_challenge(clock,actual,paths,names,expected,h,lockedAt,minimum,panel,tol)
%PATH_CHALLENGE Check one final challenger against all listed references.
% First reference is the fallback. Each paths{i} is n by h. An empty
% 0-by-0 double marks a missing method. A missing row needs a missing
% key in clock and its presence in expected. Never pad losses with zeros.
    narginchk(7,10);
    if nargin<8, minimum=3; end
    if nargin<9, panel=true; end
    if nargin<10, tol=0; end
    k=numel(names);
    assert(iscell(names) && isvector(names) && k>=3 && ...
        iscell(paths) && isvector(paths) && numel(paths)==k);
    for j=1:k
        assert(ischar(names{j}) && isrow(names{j}) && ~isempty(names{j}) && ...
            strcmp(names{j},strtrim(names{j})));
    end
    assert(numel(unique(names))==k);
    validateattributes(expected,{'double'},{'integer','finite','real','2d','ncols',2});
    assert(all(abs(expected(:))<flintmax) && size(unique(expected,'rows'),1)==size(expected,1));
    path_decision(clock,actual,actual,actual,h,lockedAt,minimum,panel,tol);
    n=size(clock,1);
    keys=clock(:,[1,3]);
    assert(all(ismember(keys,expected,'rows')));
    absent=expected(~ismember(expected,keys,'rows'),:);
    missing=zeros(1,k);
    for j=1:k
        if isa(paths{j},'double') && isequal(size(paths{j}),[0 0])
            missing(j)=n;
        else
            validateattributes(paths{j},{'double'},{'real','finite','size',[n h]});
        end
    end
    out=struct('candidate',names{k},'references',{names(1:k-1)}, ...
        'fallback',names{1},'choice',names{1},'status','UNSCORED', ...
        'missing_records',absent,'missing_paths',missing,'reasons',{{}}, ...
        'failed_against',{{}},'comparisons',{{}},'expected',size(expected,1), ...
        'observed',n,'horizon',h,'locked_at',lockedAt,'minimum',minimum, ...
        'panel',panel,'tolerance',tol);
    if isempty(expected),out.reasons{end+1}='NO_VALIDATION_KEYS';end
    if ~isempty(absent),out.reasons{end+1}='MISSING_RECORDS';end
    if any(missing),out.reasons{end+1}='MISSING_PATHS';end
    if ~isempty(out.reasons),return;end
    for j=1:k-1
        test=path_decision(clock,actual,paths{j},paths{k},h,lockedAt,minimum,panel,tol,expected);
        out.comparisons{j}=test;
        if ~strcmp(test.choice,'CANDIDATE'),out.failed_against{end+1}=names{j};end
    end
    if isempty(out.failed_against)
        out.status='PASS';
        out.choice=names{k};
    else
        out.status='RETAIN';
    end
end
