function out = scenario_cvar(losses, probabilities, alpha)
% One precommitted feasible plan per row, joint scenarios in columns.
% Return columns [expected loss, left alpha quantile, upper-tail CVaR].
validateattributes(losses,{'numeric'},{'real','finite','2d','nonempty'});
validateattributes(probabilities,{'numeric'},{'real','finite','vector','nonempty','>=',0,'<=',1});
validateattributes(alpha,{'numeric'},{'real','finite','scalar','>',0,'<',1});
L = double(losses); p = double(probabilities(:)); alpha = double(alpha);
if numel(p) ~= size(L,2) || abs(sum(p)-1) > 1e-12
    error('scenario_cvar:probability','One probability per scenario, summing to one, required.');
end
p = p/sum(p);
out = zeros(size(L,1),3);
for k = 1:size(L,1)
    [~,order] = sort(L(k,:),'ascend');
    order = order(p(order)>0);
    if alpha<=.5
        cum = cumsum(p(order)); cum(end) = 1;
        jLeft = find(cum>=alpha*(1-8*eps),1);
    else
        tailMass = cumsum(p(flip(order))); tailMass(end) = 1;
        jLeft = numel(order)-sum(1-tailMass*(1-8*eps)>=alpha);
    end
    q = L(k,order(jLeft));
    remaining = 1-alpha; tail = 0;
    for j = reshape(flip(order),1,[])
        mass = min(remaining,p(j));
        tail = tail + L(k,j)*(mass/(1-alpha));
        remaining = remaining-mass;
        if remaining<=0, break; end
    end
    out(k,:) = [L(k,:)*p,q,tail];
end
if any(~isfinite(out(:))), error('scenario_cvar:range','Rescale losses.'); end
end
