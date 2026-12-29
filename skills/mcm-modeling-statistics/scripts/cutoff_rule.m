function r=cutoff_rule(mode,rows,grid,cap,fpCost,fnCost,includeEqual)
%CUTOFF_RULE One batch, paired columns score and verified label.
% In 'check', grid is a single locked cutoff. Above-cap output is diagnostic.
    narginchk(7,7);
    validateattributes(rows,{'double'},{'real','finite','2d','nonempty','ncols',2});
    assert(all(ismember(rows(:,2),[0 1])) && isscalar(includeEqual) && islogical(includeEqual));
    validateattributes(grid,{'double'},{'real','finite','vector','nonempty'});
    assert(numel(unique(grid))==numel(grid));
    validateattributes(cap,{'double'},{'scalar','real','finite','integer','nonnegative'});
    for v={fpCost,fnCost}
        validateattributes(v{1},{'double'},{'real','scalar','finite','nonnegative'});
    end
    assert(strcmp(mode,'select') || (strcmp(mode,'check') && isscalar(grid)));
    y=rows(:,2);pos=sum(y);
    t=grid(:);rowscore=rows(:,1);
    if includeEqual,keep=rowscore>=t';else,keep=rowscore>t';end
    count=sum(keep,1)';hits=double(keep)'*y;
    fp=count-hits;fn=pos-hits;loss=fp*fpCost+fn*fnCost;
    assert(all(isfinite(loss)));
    viable=count<=cap;
    m=[t count hits fp fn hits./count hits./pos loss viable max(0,count-cap)];
    chosen=NaN;
    if strcmp(mode,'check')
        chosen=t;status='EVALUATED';
        if ~viable,status='CAP_EXCEEDED';end
    elseif any(viable)
        q=sortrows(m(viable,:),[8 2 -1]);
        chosen=q(1,1);status='LOCKED';
    else
        status='NO_FEASIBLE_RULE';
    end
    r=struct('status',status,'cutoff',chosen,'n',numel(y),'positive',pos,'values',m,...
        'fields',{{'cutoff','sent','hits','false_positive','missed','precision','recall','loss','feasible','over'}});
end
