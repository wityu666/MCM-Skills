function out=trend_check(history,reference,bounds,delay,caps)
%TREND_CHECK Bounded scenario for 25 released observations per comparable unit.
% Columns of reference refer to delay+1 through delay+h from the last
% observation. Caps order: maximum, mean, last five mean, endpoint.
% Conditional displacement limits do not give coverage or adoption.
    narginchk(3,5);
    if nargin<4,delay=0;end
    if nargin<5,caps=[7 7 7 7];end
    validateattributes(history,{'numeric'},{'nonempty','real','finite','2d','ncols',25});
    n=size(history,1);
    validateattributes(reference,{'numeric'},{'nonempty','real','finite','2d','nrows',n});
    validateattributes(bounds,{'numeric'},{'real','finite','vector','numel',2});
    validateattributes(caps,{'numeric'},{'real','finite','vector','numel',4,'nonnegative','<=',100});
    validateattributes(delay,{'numeric'},{'real','finite','integer','nonnegative','scalar'});
    delay=double(delay); caps=double(caps(:)');
    x=double(history); ref=double(reference); box=double(bounds(:)');
    h=size(ref,2); t=delay+(1:h);
    assert(n>=2 && delay+h<2^52 && box(1)<box(2) && isfinite(box(2)-box(1)));
    assert(all(x(:)>=box(1) & x(:)<=box(2)) && all(ref(:)>=box(1) & ref(:)<=box(2)));
    clip=@(z) min(1,max(0,z));
    restrict=@(z) min(box(2),max(box(1),z));
    direction=@(z) sign(z).*(abs(z)>64*eps);
    last=x(:,end); span=max(x,[],2)-min(x,[],2);
    denom=span;denom(denom==0)=1;
    y=bsxfun(@rdivide,bsxfun(@minus,x,last),denom);
    delta=diff(y,1,2);
    a=median(y(:,1:8),2);b=median(y(:,9:17),2);c=median(y(:,18:25),2);
    signed=direction(c-a);
    persistence=mean(direction(b-a).*direction(c-b)>0);
    agreement=abs(mean(signed));
    moves=bsxfun(@times,direction(delta),signed);
    increments=mean(moves(:));
    participation=clip(mean(direction(delta)~=0,2)*2);
    j=-12:12;
    slope=(y*j')/(j*j');
    same=direction(c-b)==direction(slope);
    support=clip((persistence-.42)/.48)*clip((agreement-.26)/.57)*clip((n-3)/15)* ...
        (.25+.75*clip((increments-.025)/.275))*participation.*(.5+.5*same);
    total=sum(abs(delta),2);total(total==0)=1;
    ratio=abs(y(:,1))./total;
    level=(1-support)*clip((.80-persistence)/.32)*(1-clip(median(ratio)/.40));
    line=restrict(bsxfun(@plus,last,(slope.*span)*t));
    damped=zeros(n,h);
    for i=1:n
        q=annual_path(x(i,:),h+delay,box);
        damped(i,:)=reshape(q.path(t),1,h);
    end
    trend=.5*line+.5*damped;
    center=restrict(last+span.*mean(y,2));
    step=.35*bsxfun(@times,support,trend-ref)+.25*bsxfun(@times,level,bsxfun(@minus,center,ref));
    proposal=restrict(ref+bsxfun(@times,clip(t/18),step));
    scale=mean(abs(diff(x,1,2)),2);
    limits=scale*caps;
    gap=movement(abs(proposal-ref));
    frac=ones(n,4); active=gap>limits; frac(active)=limits(active)./gap(active);
    part=min(frac,[],2);part(scale==0)=0;
    path=restrict(ref+bsxfun(@times,part,proposal-ref));
    for i=find(any(movement(abs(path-ref))>limits,2))'
        lo=0;hi=part(i);path(i,:)=ref(i,:);
        for iter=1:64
            trial=lo+(hi-lo)*.5;
            if trial==lo || trial==hi,break;end
            v=restrict(ref(i,:)+trial*(proposal(i,:)-ref(i,:)));
            if all(movement(abs(v-ref(i,:)))<=limits(i,:))
                path(i,:)=v;lo=trial;
            else
                hi=trial;
            end
        end
        part(i)=lo;
    end
    boundsOut=movement(abs(path-ref));
    assert(all(isfinite([proposal(:);path(:);limits(:);boundsOut(:);part])) && ...
        all(boundsOut(:)<=limits(:)));
    out=struct('status','SCENARIO','path',path,'proposal',proposal,'reference',ref, ...
        'steps',t,'delay',delay,'agreement',agreement,'persistence',persistence, ...
        'increments',increments,'trend_support',support,'level_support',level, ...
        'scale',scale,'allowance',limits,'fraction',part,'bound',boundsOut, ...
        'metrics',{{'maximum','path','last_block','endpoint'}});
end
function v=movement(d)
    v=[max(d,[],2),mean(d,2),mean(d(:,max(1,end-4):end),2),d(:,end)];
end
