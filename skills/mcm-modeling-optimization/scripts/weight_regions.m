function out=weight_regions(points)
%WEIGHT_REGIONS Floating-point support of p*x+(1-p)*y over a feasible menu.
% Both scores larger-is-better. Closed intervals, including point ties.
    if ~isnumeric(points) || ~isreal(points) || ~ismatrix(points) || ...
            isempty(points) || size(points,2)~=2 || any(~isfinite(points(:)))
        error('weights:input','Use a nonempty n-by-2 array of finite scores.');
    end
    points=double(points);
    n=size(points,1);
    out=struct('pareto',true(n,1),'interval',NaN(n,2),'near_boundary',false(n,1));
    for i=1:n
        dx=points(i,1)-points(:,1);
        dy=points(i,2)-points(:,2);
        slope=dx-dy;
        if any(~isfinite(slope))
            error('weights:scale','Rescale scores before subtracting.');
        end
        out.pareto(i)=~any(dx<=0 & dy<=0 & (dx<0 | dy<0));
        hi=min([1;-dy(slope<0)./slope(slope<0)]);
        lo=max([0;-dy(slope>0)./slope(slope>0)]);
        if any(slope==0 & dy<0)
            continue
        end
        out.near_boundary(i)=abs(lo-hi)<=64*eps || ...
            any(slope~=0 & abs(slope)<=64*eps*max(1,max(abs(points(:)))));
        if lo<=hi
            out.interval(i,:)=[lo,hi];
        end
    end
end
