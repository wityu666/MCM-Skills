function r = route_work(segments,dm,di,da,rho,cr,g,limit,c,n)
%ROUTE_WORK B minus A, SI units. [m, grade sine, u, v, headwind, crosswind].
% columns of segments output: rise, rolling, kinetic, air, joules, seconds,
% mean difference in watts, peak yaw in degrees, signed air exposure.
    narginchk(6,10);
    if nargin<7, g=9.81; end
    if nargin<8, limit=0; end
    if nargin<9, c=0; end
    if nargin<10, n=32; end
    for v={dm,di,da,rho,cr,g,limit,c,n}
        validateattributes(v{1},{'double'},{'scalar','finite','real'});
    end
    assert(n>=2 && n==fix(n) && mod(n,2)==0 && rho>0 && g>0 && ...
        cr>=0 && cr<1 && limit>=0 && limit<90,'Check coefficients or quadrature.');
    validateattributes(segments,{'double'},{'finite','real','2d','nonempty','ncols',6});
    p=zeros(size(segments,1),9);
    for j=1:size(segments,1)
        L=segments(j,1);s=segments(j,2);u=segments(j,3);v=segments(j,4);
        h=segments(j,5);w=segments(j,6);
        assert(L>0 && abs(s)<=1 && min(u,v)>0 && min(u,v)+h>0,'Nonphysical motion or relative flow.');
        if j>1
            before=segments(j-1,4);
            assert(abs(u-before)<=1e-10*max([1 u before]),'Missing speed change.');
        end
        yaw=atan2d(abs(w),min(u,v)+h);
        assert(yaw<=limit+1e-12,'Unknown yaw behavior.');
        if w==0
            a=u+h;b=v+h;
            i=L*(u*(3*a*a+2*a*b+b*b)+v*(a*a+2*a*b+3*b*b))/(6*(u+v));
        else
            t=(0:n)/n;
            x=sqrt((1-t)*u^2+t*v^2)+h;
            q=hypot(x,w);
            integrand=x.*q.*(1+c*(w./q).^2);
            i=L*(integrand(1)+integrand(end)+4*sum(integrand(2:2:n))+...
                2*sum(integrand(3:2:n-1)))/(3*n);
        end
        seconds=2*L/(u+v);
        parts=[dm*g*L*s dm*g*L*cr*sqrt(1-s^2) (dm+di)*(v-u)*(v+u)/2 -rho*da*i/2];
        p(j,:)=[parts sum(parts) seconds sum(parts)/seconds yaw i];
    end
    slope=-rho*sum(p(:,9))/2;
    fixed=sum(sum(p(:,1:3)));
    crit=NaN;
    side='INDEPENDENT';
    if slope~=0
        crit=-fixed/slope;
        assert(isfinite(crit),'Rescale critical area.');
        if slope<0, side='ABOVE'; else, side='BELOW'; end
    end
    joules=sum(p(:,5));seconds=sum(p(:,6));power=joules/seconds;
    assert(all(isfinite([p(:);fixed;slope;joules;seconds;power])),'Rescale.');
    r=struct('joules',joules,'seconds',seconds,'mean_delta_watts',power,...
        'critical_area',crit,'better_if',side,'fixed_joules',fixed,'area_slope',slope,'segments',p);
end
