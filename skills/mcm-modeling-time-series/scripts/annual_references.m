function a=annual_references(history,horizon,bounds,delay)
%ANNUAL_REFERENCES Fixed annual comparators for an already released prefix.
% Use 25 consecutive observations per row. No gap filling or model switching.
    narginchk(3,4);
    if nargin<4,delay=0;end
    validateattributes(history,{'numeric'},{'real','finite','nonempty','2d','ncols',25});
    validateattributes(horizon,{'double'},{'positive','integer','real','scalar','finite'});
    validateattributes(bounds,{'double'},{'real','finite','vector','numel',2});
    validateattributes(delay,{'double'},{'nonnegative','integer','real','scalar','finite'});
    lo=bounds(1);hi=bounds(2);
    assert(lo<hi && isfinite(hi-lo) && horizon+delay<2^52);
    x=double(history);
    assert(all(x(:)>=lo & x(:)<=hi));
    n=size(x,1);
    t=delay+(1:horizon);
    last=x(:,end);
    z=bsxfun(@minus,x,last);
    project=@(k) min(hi,max(lo,bsxfun(@plus,last,k*t)));
    slope=(-12:12)';
    p=struct();
    p.guard=zeros(n,horizon);
    p.last=repmat(last,1,horizon);
    p.mean5=repmat(min(hi,max(lo,last+mean(z(:,end-4:end),2))),1,horizon);
    p.mean25=repmat(min(hi,max(lo,last+mean(z,2))),1,horizon);
    p.blend=p.guard;
    p.drift=project((x(:,end)-x(:,1))/24);
    p.damped=p.guard;
    p.line=project(z*slope/(slope'*slope));
    p.five_ends=project((mean(z(:,end-4:end),2)-mean(z(:,1:5),2))/20);
    for j=1:n
        g=share_guard(x(j,:),horizon+delay,bounds);
        b=annual_blend(x(j,:),horizon+delay,bounds);
        d=annual_path(x(j,:),horizon+delay,bounds);
        p.guard(j,:)=reshape(g.path(t),1,horizon);
        p.blend(j,:)=reshape(b.path(t),1,horizon);
        p.damped(j,:)=reshape(d.path(t),1,horizon);
    end
    keys={'guard','last','mean5','mean25','blend','drift','damped','line','five_ends'};
    for j=1:numel(keys)
        v=p.(keys{j});
        assert(all(isfinite(v(:))) && all(v(:)>=lo & v(:)<=hi));
    end
    a=struct('status','COMPARATORS','names',{keys},'steps',t,'delay',delay,'history',25,'forecasts',p);
end
