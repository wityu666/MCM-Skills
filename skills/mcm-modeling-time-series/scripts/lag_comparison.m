function r=lag_comparison(y,lags,targets,released,asOf)
%LAG_COMPARISON Paired one-step evaluation. Zero-based label and publication slots.
% NaN marks a missing value. 'available' and 'scored' are logical arrays.
% Reason codes 0 ready, 1 short history, 2 missing, 3 not yet published.
    narginchk(3,5);
    validateattributes(y,{'double'},{'vector','real','nonempty'});
    assert(~any(isinf(y)));
    y=y(:);n=numel(y);
    validateattributes(lags,{'double'},{'real','vector','integer','positive','nonempty','finite'});
    validateattributes(targets,{'double'},{'real','vector','integer','positive','nonempty','finite','<',n});
    lags=lags(:)';targets=targets(:);
    assert(numel(lags)==numel(unique(lags)) && all(diff(targets)>0));
    if nargin<4,released=(0:n-1)';end
    if nargin<5,asOf=n-1;end
    validateattributes(asOf,{'double'},{'real','scalar','integer','finite','>=',targets(end)});
    validateattributes(released,{'double'},{'real','vector','numel',n});
    released=released(:);
    ok=~isnan(released);
    assert(all(isfinite(released(ok))) && all(fix(released(ok))==released(ok)) && ...
        all(released(ok)>=find(ok)-1) && all(isnan(y(~ok))));
    j=targets-lags;
    ix=max(1,j+1);
    donor=reshape(y(ix(:)),size(j));at=reshape(released(ix(:)),size(j));
    reason=double(j<0);
    reason(j>=0 & isnan(donor))=2;
    reason(j>=0 & ~isnan(donor) & at>=targets)=3;
    donor(reason~=0)=NaN;
    actual=y(targets+1);actual(released(targets+1)>asOf)=NaN;
    use=~isnan(actual) & all(reason==0,2);
    mae=NaN(size(lags));wape=mae;denom=NaN;
    if any(use)
        v=abs(actual(use)-donor(use,:));
        mae=mean(v,1);denom=sum(abs(actual(use)));
        assert(all(isfinite(mae)) && isfinite(denom));
        if denom>0
            wape=sum(v,1)/denom;
            assert(all(isfinite(wape)));
        end
    end
    r=struct('n',sum(use),'targets',targets,'lags',lags,'predictions',donor,...
        'available',reason==0,'reason',reason,'actual',actual,'scored',use,...
        'absolute_total',denom,'zero_count',sum(actual(use)==0),'mae',mae,'wape',wape);
end
