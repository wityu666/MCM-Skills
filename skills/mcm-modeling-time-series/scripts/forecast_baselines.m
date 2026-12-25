function out = forecast_baselines(values, knownAt, origins, horizon, period)
% Indices in the input and result use zero-based steps to match forecast_check.py.
% Each row is [origin, last_known, horizon, target_step, actual, naive, seasonal].
validateattributes(values,{'numeric'},{'real','finite','vector','nonempty'});
validateattributes(knownAt,{'numeric'},{'real','finite','vector','integer','numel',numel(values)});
validateattributes(origins,{'numeric'},{'real','finite','vector','nonempty','integer','nonnegative'});
validateattributes(horizon,{'numeric'},{'real','scalar','finite','integer','positive'});
validateattributes(period,{'numeric'},{'real','scalar','finite','integer','positive'});
y = double(values(:)); r = double(knownAt(:)); k = double(origins(:));
horizon = double(horizon); period = double(period);
if any(r<(0:numel(y)-1)') || any(diff(r)<0) || any(diff(k)<=0) || k(end)+horizon>=numel(y)
    error('forecast_baselines:time','Check release times, origins and full evaluation horizons.');
end
out = zeros(numel(k)*horizon,7);
for j = 1:numel(k)
    n = sum(r<=k(j));
    if n < period, error('forecast_baselines:history','Insufficient available history.'); end
    gap = k(j)+1-n;
    for h = 1:horizon
        s = n-period+1+mod(gap+h-1,period);
        out((j-1)*horizon+h,:) = [k(j),n-1,h,k(j)+h,y(k(j)+h+1),y(n),y(s)];
    end
end
end
