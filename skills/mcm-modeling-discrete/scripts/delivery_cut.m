function r=delivery_cut(s,q,limits,loss)
%DELIVERY_CUT Small bipartite one-step transshipment with a common loss.
% Certificate only. Recipient indices begin at 1; supply and limits are gross.
% NaN for the loss limit means infeasible even at zero loss or no demand.
    if nargin<4, loss=0; end
    validateattributes(s,{'double'},{'vector','nonnegative','nonempty','finite','real'});
    validateattributes(q,{'double'},{'vector','nonnegative','nonempty','finite','real'});
    validateattributes(limits,{'double'},{'size',[numel(s) numel(q)],'finite','nonnegative','real'});
    validateattributes(loss,{'double'},{'scalar','finite','real','nonnegative','<',1});
    s=s(:);q=q(:);m=numel(q);
    assert(m<=16 && isfinite(sum(s)) && isfinite(sum(q)),'Check recipients and scale.');
    worst=0;which=[];lim=1;critical=[];
    tol=1e-10*max(sum(q),1e-18);
    if ~any(q), lim=NaN; end
    for mask=1:(2^m-1)
        ids=find(bitget(mask,1:m));
        need=sum(q(ids));cap=sum(min(s,sum(limits(:,ids),2)));
        z=need-(1-loss)*cap;
        if z>worst, worst=z;which=ids;end
        if need<=0,continue;end
        if need>cap+tol || cap==0
            if ~isnan(lim),critical=ids;end
            lim=NaN;
        elseif ~isnan(lim) && max(0,1-need/cap)<lim
            lim=max(0,1-need/cap);critical=ids;
        end
    end
    r=struct('needed',sum(q),'delivered',sum(q)-worst,'shortfall',worst,...
        'cut',which,'feasible',worst<=tol,'loss_limit',lim,'loss_cut',critical,'tolerance',tol);
end
