function out=path_ladder(clock,actual,paths,names,expected,h,lockedAt,minimum,panel,tol)
%PATH_LADDER Promote only over all accepted predecessors on the same roster.
% paths and names are ordered cell vectors, starting with the fallback.
    narginchk(7,10);
    if nargin<8, minimum=3; end
    if nargin<9, panel=true; end
    if nargin<10, tol=0; end
    n=numel(names);
    assert(iscell(names) && isvector(names) && n>=2 && ...
        iscell(paths) && isvector(paths) && numel(paths)==n);
    for j=1:n
        assert(ischar(names{j}) && isrow(names{j}) && ~isempty(names{j}) && ...
            strcmp(names{j},strtrim(names{j})));
    end
    assert(numel(unique(names))==n);
    kept=zeros(1,n); kept(1)=1; selected=1; checks=cell(n-1,1);
    for j=2:n
        promoted=true; results=cell(1,selected);
        for k=1:selected
            z=path_decision(clock,actual,paths{kept(k)},paths{j}, ...
                h,lockedAt,minimum,panel,tol,expected);
            results{k}=z;
            promoted=promoted && strcmp(z.choice,'CANDIDATE');
        end
        checks{j-1}=struct('candidate',names{j},'references',{names(kept(1:selected))}, ...
            'comparisons',{results},'promoted',promoted);
        if promoted, selected=selected+1; kept(selected)=j; end
    end
    out=struct('order',{names},'choice',names{kept(selected)},'accepted',{names(kept(1:selected))}, ...
        'checks',{checks},'horizon',h,'locked_at',lockedAt,'validation_rows',size(actual,1));
end
