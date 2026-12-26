function out=calendar_replay(prices,requested,available,fees,initial)
%CALENDAR_REPLAY Simulate requested all-in states, cash=0 and assets=1..M.
% T by M, NaN means no executable quote. At tick t use information from 0..t-1.
% A blocked switch is discarded. Liquidation needs an explicit, filled request.
% Columns: state, units, pretrade, marked, fee, blocked, legs, drawdown.
    narginchk(4,5);
    if nargin<5, initial=1; end
    [T,M]=size(prices);
    if ~isnumeric(prices) || ~isreal(prices) || ~ismatrix(prices) || isempty(prices) || ...
            any(isinf(prices(:)) | prices(:)<=0) || ~vector(requested,T) || ...
            ~vector(available,T) || ~vector(fees,M) || ~vector(initial,1) || initial<=0
        error('calendar_replay:panel','Invalid panel, inputs or capital.');
    end
    p=double(prices); r=double(requested(:)); a=double(available(:)); f=double(fees(:));
    if any(r<0 | r>M | r~=floor(r)) || any(a<0 | a~=floor(a) | a>=(1:T)') || any(f<0 | f>=1)
        error('calendar_replay:timing','Invalid requests, availability or fees.');
    end
    x=double(initial); peak=x; state=0; mark=nan(1,M); ledger=zeros(T,8);
    for i=1:T
        row=p(i,:); dest=r(i); q=isfinite(row);
        mark(q)=row(q);
        before=x;
        if state>0, before=x*mark(state); end
        blocked=state~=dest && ((state>0 && ~q(state)) || (dest>0 && ~q(dest)));
        cost=0;legs=0;
        if ~blocked && state~=dest
            if state>0
                cost=before*f(state); x=before-cost; legs=legs+1;
            end
            if dest>0
                gross=x/(1+f(dest)); cost=cost+gross*f(dest); x=gross/row(dest); legs=legs+1;
            end
            state=dest;
        end
        value=x;
        if state>0, value=x*mark(state); end
        if ~isfinite(x) || ~isfinite(value) || min(x,value)<=0 || abs(before-value-cost)>1e-11*before
            error('calendar_replay:balance','Invalid ledger balance.');
        end
        peak=max(peak,value);
        ledger(i,:)=[state x before value cost blocked legs 1-value/peak];
    end
    final_cash=[];
    if state==0, final_cash=x; end
    out=struct('ledger',ledger,'marked',value,'final_cash',final_cash,...
        'fees',sum(ledger(:,5)),'blocked',sum(ledger(:,6)),'legs',sum(ledger(:,7)),...
        'max_drawdown',max(ledger(:,8)));
end

function ok=vector(v,n)
    ok=isnumeric(v) && isreal(v) && isvector(v) && numel(v)==n && all(isfinite(v(:)));
end
