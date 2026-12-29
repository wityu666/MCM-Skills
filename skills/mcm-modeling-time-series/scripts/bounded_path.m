function out=bounded_path(history,m,h,delay,budget)
%BOUNDED_PATH Structural forecast with a budget on MAE above seasonal naive.
% Supply only an already available regular history. Delay counts missing
% releases between its end and the issue date, not internal missing cells.
    narginchk(3,5);
    if nargin<4,delay=0;end
    if nargin<5,budget=min(6,1+sqrt(h/m));end
    validateattributes(history,{'double'},{'real','finite','vector','nonempty'});
    validateattributes(m,{'double'},{'real','finite','integer','positive','scalar'});
    validateattributes(h,{'double'},{'real','finite','integer','positive','scalar'});
    validateattributes(delay,{'double'},{'real','integer','nonnegative','finite','scalar'});
    validateattributes(budget,{'double'},{'real','finite','nonnegative','scalar'});
    y=history(:);n=numel(y);
    a=guard_path(y,m,h,1,2,0,delay);s=a.seasonal;d=a.damped;
    scale=mean(abs(y(1+m:end)-y(1:end-m)));
    recent=y(max(1,n-max(5*m,18)+1):end);
    variation=sum(abs(diff(recent)));
    annual=sum(abs(recent(m+1:end)-recent(1:end-m)));
    wd=0;wn=0;drift=0;
    if annual==0
        raw=s;
    elseif m==1
        e=abs(recent(end)-recent(1))/variation;
        wd=min(1,max(0,2*e-.5));
        if wd==0 || ((recent(end)>recent(1))==(y(end)>y(1)))
            drift=.25*(1-wd)*(y(end)-y(1))/(n-1);
        end
        raw=s+wd*(d-s)+drift*(delay+(1:h)');
    else
        ratio=(variation/(numel(recent)-1))/(annual/(numel(recent)-m));
        wn=.25*max(0,min(1,3-2*ratio));wd=.5;
        raw=(.5-wn)*s+.5*d+wn*y(end);
    end
    rad=budget*scale;
    dist=mean(abs(raw-s));factor=1;
    if dist>0,factor=min(1,rad/dist);end
    path=s+factor*(raw-s);
    assert(all(isfinite([scale;variation;annual;raw;rad;dist;path])),'Rescale data.');
    out=struct('origin',n-1+delay,'last_known',n-1,'horizon',h,'period',m,'delay',delay,...
        'budget',budget,'mae_increase_bound',rad,'scale',scale,'weight_on_damped',wd,...
        'weight_on_last',wn,'drift_slope',drift,'factor',factor,'seasonal',s,'raw',raw,'path',path);
end
