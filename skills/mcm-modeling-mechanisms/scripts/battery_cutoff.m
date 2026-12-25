function out = battery_cutoff(dt, amps, z, q, a, b, r0, r1, c, cut, vp)
% Time s, I A, SOC fraction, capacity Ah, OCV = a+b*SOC, R ohm, C F, cutoff V.
% Trace columns [duration_s, end_s, soc, polarization_v, start_v, end_v].
if nargin<11, vp=0; end
validateattributes(dt,{'numeric'},{'vector','positive','real','finite','nonempty'});
validateattributes(amps,{'numeric'},{'vector','nonnegative','real','finite','numel',numel(dt)});
params={z,q,a,b,r0,r1,c,cut,vp};
for j=1:numel(params)
    validateattributes(params{j},{'numeric'},{'real','scalar','finite'});
    params{j}=double(params{j});
end
[z,q,a,b,r0,r1,c,cut,vp]=params{:};
tau=r1*c;
if z<0 || z>1 || q<=0 || b<0 || r0<0 || r1<=0 || c<=0 || tau<=0 || ~isfinite(tau) || ~isfinite(3600*q)
    error('battery_cutoff:domain','Check SOC, units and circuit domains.');
end
trace=zeros(numel(dt),6); elapsed=0;
for j=1:numel(dt)
    I=double(amps(j)); rate=I/(3600*q);
    if I>0 && (rate==0 || ~isfinite(rate)), error('battery_cutoff:scale','Rescale current.'); end
    empty=Inf;
    if z==0, empty=0; elseif rate>0, empty=z/rate; end
    h=min(empty,double(dt(j)));
    polar=@(t) vp+(I*r1-vp)*(-expm1(-t/tau));
    voltage=@(t) a+b*(z-rate*t)-I*r0-polar(t);
    v0=voltage(0); event='';
    if any(~isfinite([v0,voltage(h)])), error('battery_cutoff:state','Nonfinite state.'); end
    if empty<=dt(j), event='empty'; end
    if z>0 && v0<=cut
        h=0; event='voltage';
    elseif z>0 && voltage(h)<=cut
        left=0; right=h;
        for k=1:64
            mid=(left+right)/2;
            if voltage(mid)>cut, left=mid; else, right=mid; end
        end
        h=right; event='voltage';
    end
    vp=polar(h); z=z-rate*h;
    if h==empty, z=0; end
    elapsed=elapsed+h;
    trace(j,:)=[h,elapsed,z,vp,v0,a+b*z-I*r0-vp];
    if any(~isfinite(trace(j,:))), error('battery_cutoff:state','Nonfinite trace.'); end
    if ~isempty(event)
        out=struct('event',event,'time_to_empty_s',elapsed,'observed_s',elapsed,'trace',trace(1:j,:));
        return;
    end
end
out=struct('event','right_censored','time_to_empty_s',[],'observed_s',elapsed,'trace',trace);
end
