function out=report_odds(q,a,b,s,p,k,independent)
%REPORT_ODDS False reports and conditional odds given a positive report.
% q is agreement among non-sources, a and b are decision probabilities
% given agreement and disagreement. s is sensitivity, p is the source prior.
    narginchk(5,7);
    if nargin<6, k=1; end
    if nargin<7, independent=false; end
    for x={q,a,b,s,p}
        validateattributes(x{1},{'double'},{'real','scalar','finite','>=',0,'<=',1});
    end
    validateattributes(k,{'double'},{'scalar','integer','finite','real','>=',1,'<=',1e15});
    validateattributes(independent,{'logical'},{'scalar'});
    fp=min(1,q*a+(1-q)*b);
    w=(1-p)*fp; r=p*s; t=w+r;
    given=[]; search=[];
    if t>0, given=w/t; end
    if independent || k==1
        search=1;
        if fp<1, search=-expm1(k*log1p(-fp)); end
    end
    out=struct('false_positive',fp,'non_source_odds',odds(fp,1-fp), ...
        'positive_mass',t,'wrong_given_positive',given,'posterior_wrong_odds',odds(w,r), ...
        'comparisons',k,'any_non_source',[fp min(1,k*fp)],'independent_any',search);
end

function out=odds(a,b)
    if b>0
        out=struct('state','FINITE','value',a/b);
        assert(isfinite(out.value));
    elseif a>0
        out=struct('state','INFINITE','value',[]);
    else
        out=struct('state','UNDEFINED','value',[]);
    end
end
