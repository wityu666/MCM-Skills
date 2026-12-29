function r=phase_bridge(y,h,period,cycles,tau,coverage,q,minBlocks,lower)
%PHASE_BRIDGE Decay the last anomaly, retaining phase-specific levels.
% NaN denotes missing observations. Block starts are zero-based positions.
    narginchk(1,9);
    if nargin<2,h=48;end
    if nargin<3,period=24;end
    if nargin<4,cycles=28;end
    if nargin<5,tau=12;end
    if nargin<6,coverage=.95;end
    if nargin<7,q=.8;end
    if nargin<8,minBlocks=4;end
    if nargin<9,lower=[];end
    validateattributes(q,{'double'},{'scalar','real','finite','positive','<',1});
    validateattributes(minBlocks,{'double'},{'scalar','integer','positive','finite'});
    f=phase_reversion(y,h,period,cycles,tau,coverage);
    y=y(f.history_start+1:end);
    g=y(period:period:end);
    current=median(g(~isnan(g)));
    departure=f.last-current;
    v=f.centers(1+mod((0:h-1)',period))+f.weights*departure;
    assert(isfinite(departure) && all(isfinite(v)));
    if ~isempty(lower)
        validateattributes(lower,{'double'},{'scalar','real','finite'});
        assert(all(y(~isnan(y))>=lower));
        v=max(v,lower);
    end
    stride=ceil(h/period)*period;
    n=numel(y);
    starts=n-(stride:stride:n)';
    blocks=zeros(numel(starts),2);used=false(numel(starts),1);
    for i=1:numel(starts)
        a=starts(i);
        span=y(a+(1:h));
        if all(isfinite(span))
            blocks(i,:)=[a+f.history_start max(span)];
            used(i)=true;
        end
    end
    blocks=blocks(used,:);
    rank=NaN;typical=NaN;val=NaN;status='INSUFFICIENT_BLOCKS';
    if size(blocks,1)>=minBlocks
        u=sort(blocks(:,2));
        typical=median(u);
        assert(isfinite(typical));
        rank=ceil(q*numel(u));
        val=u(rank);
        status='HISTORICAL_ONLY';
    end
    r=struct('path',v,'previous',f.path,'departure',departure,'phase_center',current,...
        'path_maximum',max(v),'blocks',blocks,'dropped',starts(~used)+f.history_start,...
        'stride',stride,'median_peak',typical,'quantile_peak',val,'quantile',q,...
        'rank',rank,'peak_status',status);
end
