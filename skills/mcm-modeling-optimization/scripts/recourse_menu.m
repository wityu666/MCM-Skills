function r=recourse_menu(x,p)
%RECOURSE_MENU Cell array of plan-by-state utilities for permitted moves.
% [] or NaN indicates an explicitly infeasible move, not missing data.
% Indices are one-based. All states require feasibility. Floating-point ties.
    narginchk(1,2);
    assert(iscell(x) && ismatrix(x) && ~isempty(x));
    [m,n]=size(x);v=NaN(m,n);modes=cell(m,n);
    for j=1:numel(x)
        a=x{j};
        assert(isa(a,'double') && isreal(a) && (isempty(a) || isvector(a)) && ~any(isinf(a)));
        if any(~isnan(a))
            v(j)=max(a(~isnan(a)));
            modes{j}=find(a==v(j));
        end
    end
    assert(all(any(isfinite(v),1)),'A state has no feasible plan.');
    z=v;z(isnan(z))=-Inf;
    oracle=max(z,[],1);
    eligible=find(all(isfinite(v),2));
    regret=oracle-v;assert(~any(isinf(regret(:))));
    worst=NaN(m,1);choice=[];expected=[];value=[];opt=[];evpi=[];
    status='NO_COMMON_PLAN';
    if ~isempty(eligible)
        status='FEASIBLE';
        worst(eligible)=max(regret(eligible,:),[],2);
        choice=find(worst==min(worst(eligible)));
    end
    if nargin>1
        validateattributes(p,{'double'},{'vector','real','finite','nonnegative','numel',n});
        assert(abs(sum(p)-1)<=1e-10);
        p=p(:)/sum(p);expected=v*p;
        assert(all(isfinite(expected(eligible))));
        if ~isempty(eligible)
            value=max(expected(eligible));opt=find(expected==value);
            evpi=oracle*p-value;assert(isfinite(evpi));
        end
    end
    r=struct('status',status,'eligible',eligible,'best_by_state',v,'recovery_choices',{modes},...
        'clairvoyant',oracle,'regrets',regret,'worst_regret',worst,'minimax_choices',choice,...
        'expected',expected,'expected_choices',opt,'value',value,'evpi',evpi);
end
