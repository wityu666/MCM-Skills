function out = check_operations(history, startTime, stopTime)
% One row per visitor: [arrival, release, departure], NaN for a pending stage.
% Window is [startTime, stopTime). Initial and final stocks are left limits.
validateattributes(history,{'double'},{'real','2d','ncols',3});
validateattributes(startTime,{'numeric'},{'real','finite','scalar'});
validateattributes(stopTime,{'numeric'},{'real','finite','scalar','>',startTime});
a = history(:,1); r = history(:,2); d = history(:,3);
assert(all(isfinite(a)) && ~any(isinf(r) | isinf(d)), 'Times must be finite or pending.');
r(isnan(r))=Inf; d(isnan(d))=Inf;
assert(all(a<=r & r<=d),'Invalid arrival, release or exit time.');
entering = sum(a>=startTime & a<stopTime);
leaving = sum(d>=startTime & d<stopTime);
initial = sum(a<startTime & d>=startTime);
final = sum(a<stopTime & d>=stopTime);
assert(initial+entering-leaving==final,'Invalid stock conservation.');
% Peak after simultaneous arrivals and releases, including the left endpoint.
times = unique([double(startTime);a(a>=startTime & a<stopTime)]);
aa = sort(a); rr = sort(r); i=0; j=0; peak=0;
for k = 1:numel(times)
    while i<numel(aa) && aa(i+1)<=times(k), i=i+1; end
    while j<numel(rr) && rr(j+1)<=times(k), j=j+1; end
    peak = max(peak,i-j);
end
out = struct('arrivals',entering,'exits',leaving,'stock_start',initial,'stock_end',final, ...
    'growth',entering-leaving,'peak_unreleased',peak,'unreleased_end',sum(a<stopTime & r>=stopTime));
end
