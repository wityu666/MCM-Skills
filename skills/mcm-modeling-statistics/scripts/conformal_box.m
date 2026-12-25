function out = conformal_box(y, lo, hi, newLo, newHi, alpha, scale)
% Each row is one exchangeable unit. Use column vectors for scalar responses.
% Expansion-only split conformal box with fixed, training-only scales.
validateattributes(alpha,{'numeric'},{'real','finite','scalar','>',0,'<',1});
v = {y,lo,hi,newLo,newHi};
for k = 1:numel(v)
    validateattributes(v{k},{'numeric'},{'real','finite','nonempty','2d'});
end
[n,d] = size(y);
if ~isequal(size(y),size(lo),size(hi)) || ~isequal(size(newLo),size(newHi)) || size(newLo,2) ~= d
    error('conformal_box:shape','Observation and interval shapes must match.');
end
y = double(y); lo = double(lo); hi = double(hi);
newLo = double(newLo); newHi = double(newHi);
if any(lo(:)>hi(:)) || any(newLo(:)>newHi(:))
    error('conformal_box:crossed','Crossed interval endpoints.');
end
if nargin < 7, scale = ones(1,d); end
validateattributes(scale,{'numeric'},{'real','finite','vector','positive','numel',d});
scale = double(reshape(scale,1,[]));
level = double(alpha); tail = floor((n+1)*level);
if (tail+1)/(n+1) <= level
    tail = tail+1;
elseif tail/(n+1) > level
    tail = tail-1;
end
k = (n+1)-tail;
out = struct('status','UNBOUNDED','calibration_units',n,'responses',d, ...
             'rank',k,'radius',[],'lower',[],'upper',[]);
if k > n, return; end
scores = max(max(lo-y,y-hi),0)./scale;
rowMax = sort(max(scores,[],2));
out.status = 'FINITE';
out.radius = rowMax(k);
out.lower = newLo-rowMax(k)*scale;
out.upper = newHi+rowMax(k)*scale;
if any(~isfinite([rowMax;out.lower(:);out.upper(:)]))
    error('conformal_box:range','Rescale inputs.');
end
end
