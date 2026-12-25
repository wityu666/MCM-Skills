function out = weak_sindy(t, state, library, window, stride, threshold)
% Rows are time points. Columns are separate states or candidate terms.
% Compact weak test functions and normalized sequential thresholded LS.
validateattributes(t,{'numeric'},{'real','finite','vector','nonempty'});
validateattributes(state,{'numeric'},{'real','finite','2d','nonempty'});
validateattributes(library,{'numeric'},{'real','finite','2d','nonempty'});
validateattributes(window,{'numeric'},{'real','finite','integer','scalar','>=',5,'<=',numel(t)});
validateattributes(stride,{'numeric'},{'real','finite','integer','scalar','positive'});
validateattributes(threshold,{'numeric'},{'real','finite','scalar','nonnegative'});
t = double(t(:)); state = double(state); library = double(library);
window = double(window); stride = double(stride); threshold = double(threshold);
if any(diff(t) <= 0) || size(state,1) ~= numel(t) || size(library,1) ~= numel(t)
    error('weak_sindy:alignment','Times must increase and all rows must correspond.');
end
start = 1:stride:(numel(t)-window+1);
G = zeros(numel(start),size(library,2));
b = zeros(numel(start),size(state,2));
for k = 1:numel(start)
    r = start(k):(start(k)+window-1);
    time = t(r); width = time(end)-time(1); s = (time-time(1))/width;
    phi = (4*s.*(1-s)).^3;
    dphi = 192*(s.*(1-s)).^2.*(1-2*s)/width;
    dt = diff(time); w = ([0;dt]+[dt;0])/2;
    G(k,:) = (w.*phi).' * library(r,:);
    b(k,:) = -(w.*dphi).' * (state(r,:)-state(r(1),:));
end
scale = sqrt(sum(G.^2,1));
if any(~isfinite([scale(:); b(:)])) || any(scale==0)
    error('weak_sindy:degenerate','Check scales and excitation.');
end
D = G./scale; rnk = rank(D);
if rnk < size(D,2)
    error('weak_sindy:rank','Nonidentifiable library. Reduce terms or add excitation.');
end
coef = zeros(size(D,2),size(b,2));
for j = 1:size(b,2)
    magnitude = norm(b(:,j));
    if magnitude == 0, continue; end
    active = 1:size(D,2);
    while ~isempty(active)
        theta = D(:,active) \ (b(:,j)/magnitude);
        keep = abs(theta) >= threshold;
        if all(keep)
            coef(active,j) = theta.*magnitude./scale(active).';
            break;
        end
        active = active(keep);
    end
end
res = sqrt(sum((G*coef-b).^2,1));
condition = cond(D);
if any(~isfinite([coef(:);res(:);condition]))
    error('weak_sindy:nonfinite','Rescale data.');
end
out = struct('coefficients',coef,'rank',rnk,'condition',condition, ...
             'windows',numel(start),'weak_residual_norm',res);
end
