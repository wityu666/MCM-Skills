function out=maturity_profile(time,response,query,reference,exponent,shapeBounds,amplitudeBounds,budget,gridPoints)
%MATURITY_PROFILE Bounded age-response, equal weight per distinct age.
% y=b*exp(k*(1-(reference/time)^exponent)). Positive times are in
% the same unit throughout. Fixed reference and exponent. See maturity-profile.md.
    narginchk(8,9);
    if nargin<9, gridPoints=161; end
    validateattributes(reference,{'numeric'},{'scalar','real','finite','positive'});
    validateattributes(exponent,{'numeric'},{'scalar','real','finite','positive'});
    validateattributes(time,{'numeric'},{'real','finite','vector','nonempty','positive'});
    validateattributes(response,{'numeric'},{'real','finite','vector','nonnegative','numel',numel(time)});
    validateattributes(query,{'numeric'},{'real','finite','vector','nonempty','positive'});
    validateattributes(shapeBounds,{'numeric'},{'real','finite','vector','numel',2,'positive'});
    validateattributes(amplitudeBounds,{'numeric'},{'real','finite','vector','numel',2,'nonnegative'});
    assert(shapeBounds(1)<shapeBounds(2) && amplitudeBounds(1)<amplitudeBounds(2));
    reference=double(reference); exponent=double(exponent);
    [ages,~,idx]=unique(double(time(:))); n=numel(ages);
    assert(n>=2,'Two independent ages are required.');
    num=accumarray(idx,1);
    y=accumarray(idx,double(response(:))./num(idx));
    z=double(query(:));
    a=[ages;z];
    clock=exp(-expm1(exponent*(log(reference)-log(a))));
    assert(all(isfinite(clock)) && all(clock>0) && numel(unique(clock))==numel(unique(a)), ...
        'Check the time span or response scaling.');
    u=profile_calibration(clock(1:n),y,'power',shapeBounds,[0 0],amplitudeBounds, ...
        ones(n,1),budget,clock(n+1:end),gridPoints);
    lim=u.parameters(2)*exp(u.parameters(3));
    level=y(end)*ones(size(z));
    delta=abs(u.predictions-level);
    assert(isfinite(lim) && all(isfinite(delta)));
    outside=z<ages(1) | z>ages(end);
    flags=u.flags;
    if u.dof==0, flags{end+1}='NO_RESIDUAL_DF'; end
    if any(outside), flags{end+1}='OUTSIDE_OBSERVED_AGE'; end
    status='INTERIOR';
    if ~isempty(flags), status='LIMITED'; end
    out=struct('ages',ages,'means',y,'replicates',num,'parameters',u.parameters(2:3), ...
        'reference',reference,'exponent',exponent,'limiting_response',lim,...
        'fitted',u.fitted,'rss',u.rss,'rank',u.rank,'dof',u.dof, ...
        'scaled_condition',u.scaled_condition,'shape_components',u.shape_components, ...
        'predictions',u.predictions,'lower',u.lower,'upper',u.upper,'outside',outside, ...
        'last_observed',level,'deviation_from_last',delta,'flags',{flags},'status',status);
end
