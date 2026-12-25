function out = robust_box(plans, lower, upper)
% Score an already feasible finite menu under shared box cost uncertainty.
validateattributes(plans,{'numeric'},{'real','finite','nonempty','2d'});
validateattributes(lower,{'numeric'},{'real','finite','vector','numel',size(plans,2)});
validateattributes(upper,{'numeric'},{'real','finite','vector','numel',size(plans,2)});
x = double(plans); a = double(lower(:)).'; b = double(upper(:)).';
if any(a>b), error('robust_box:order','Crossed bounds.'); end
hi = repmat(b,size(x,1),1); lo = repmat(a,size(x,1),1);
corner = hi; corner(x<0) = lo(x<0);
bestCorner = lo; bestCorner(x<0) = hi(x<0);
worst = sum(x.*corner,2); best = sum(x.*bestCorner,2);
if any(~isfinite([worst;best])), error('robust_box:range','Rescale inputs.'); end
out = struct('worst',worst,'best',best,'worst_corner',corner, ...
             'minimax_rows',find(worst==min(worst)));
end
