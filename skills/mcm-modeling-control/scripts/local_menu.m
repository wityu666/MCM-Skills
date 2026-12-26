function out = local_menu(reward, allowed, separable, available)
%LOCAL_MENU Select one action per independent row, maximizing its reward.
% Rows are decision epochs at ticks 1..T. Input time stamps are optional.
% Do not pass future realized outcomes or actions coupled across rows.
% Exact ties use the first column. Choice 0 / NaN means no legal choice.
    if ~(islogical(separable) && isscalar(separable) && separable)
        error('menu:coupled','Confirm independent feasible sets and additive rewards.');
    end
    if ~isnumeric(reward) || ~isreal(reward) || ~ismatrix(reward) || isempty(reward)
        error('menu:score','Use a nonempty real reward matrix.');
    end
    if isinteger(reward) && (any(reward(:) > flintmax) || any(reward(:) < -flintmax))
        error('menu:precision','Rescale integer rewards to preserve ordering.');
    end
    if ~islogical(allowed) || ~isequal(size(allowed),size(reward))
        error('menu:shape','Use a logical mask of the same size.');
    end
    reward = double(reward);
    if any(~isfinite(reward(allowed))) || any(isinf(reward(:)))
        error('menu:finite','Only ineligible rewards may be NaN. No infinite values.');
    end
    n = size(reward,1);
    if nargin > 3
        if ~isnumeric(available) || ~isreal(available) || ~isvector(available) || numel(available)~=n
            error('menu:clock','One numeric timestamp per decision.');
        end
        stamp = double(available(:));
        if any(~isfinite(stamp) | stamp<0 | stamp~=fix(stamp) | stamp>(1:n)')
            error('menu:future','Input must be available by its decision tick.');
        end
    end
    reward(~allowed) = -Inf;
    [value,choice] = max(reward,[],2);
    ties = sum(allowed & bsxfun(@eq,reward,value),2);
    value(ties==0) = NaN;
    choice(ties==0) = 0;
    out = struct('choice',choice,'value',value,'ties',ties,'feasible',sum(allowed,2));
end
