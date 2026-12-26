function out=minimax_regret(utilities,feasible)
%MINIMAX_REGRET Scenarios by choices, common units and larger-is-better.
% A false entry indicates an infeasible option, not a missing observation.
    if ~isnumeric(utilities) || ~isreal(utilities) || ~ismatrix(utilities) || ...
            isempty(utilities) || any(~isfinite(utilities(:))) || ~islogical(feasible) || ...
            ~isequal(size(feasible),size(utilities)) || any(~any(feasible,2))
        error('regret:input','Need a complete finite table, mask and at least one option in each row.');
    end
    v=double(utilities);
    v(~feasible)=-Inf;
    bounds=max(v,[],2);
    regret=bsxfun(@minus,bounds,v);
    if any(~isfinite(regret(feasible)))
        error('regret:overflow','Rescale scores.');
    end
    allowed=all(feasible,1);
    worst=max(regret,[],1);
    worst(~allowed)=NaN;
    winners=[];
    if any(allowed)
        winners=find(allowed & worst==min(worst(allowed)));
    end
    out=struct('scenario_best',bounds,'worst_regret',worst,'choices',winners,...
        'binding_scenarios',bsxfun(@eq,regret,worst));
end
