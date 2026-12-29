function r=benefit_account(offers,baseline,changes,costs,unit)
%BENEFIT_ACCOUNT Scenario accounting for one common outcome window.
% changes are post-minus-baseline differences per offer. No effect is fitted.
    narginchk(4,5);
    if nargin<5, unit=1e6; end
    validateattributes(offers,{'double'},{'real','finite','vector','integer','nonnegative','nonempty','<=',1e15});
    validateattributes(baseline,{'double'},{'real','finite','vector','>=',0,'<=',1,'numel',numel(offers)});
    validateattributes(changes,{'double'},{'real','finite','vector','numel',numel(offers)});
    validateattributes(costs,{'double'},{'real','finite','vector','nonnegative','numel',numel(offers)});
    validateattributes(unit,{'double'},{'real','finite','scalar','positive'});
    post=baseline(:)+changes(:);
    assert(all(post>=0 & post<=1));
    increments=offers(:).*changes(:); total=sum(offers); cost=sum(costs);
    assert(cost>0 && isfinite(cost));
    gain=sum(increments); rate=gain/cost*unit; assert(isfinite(rate));
    per=[];
    if total>0, per=gain/total; end
    r=struct('status','CONDITIONAL','post',post,'increments',increments, ...
        'assigned',total,'cost',cost,'difference',gain,'per_assigned',per, ...
        'per_cost_unit',rate,'unit',unit,'causal_estimate',false);
end
