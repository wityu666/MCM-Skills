function out=issue_scenarios(years,values,releases,ids,t,h,k,start,bounds,pointLimit,memory)
%ISSUE_SCENARIOS Limit every scenario to the same released prefix and roster.
if nargin<10, pointLimit=[]; end
if nargin<11, memory=50; end
validateattributes(memory,{'double'},{'scalar','real','finite'});
if ~ismember(memory,[15,50])
    error('issue_scenarios:memory','Declare either 15 or 50 years of memory.');
end
out=issue_panel(years,values,releases,ids,t,h,k,start,bounds,pointLimit);
out.scenario=[];
if strcmp(out.status,'ISSUED')
    mask=years>=out.history_start & years<=out.available_through;
    x=values(:,mask); x=x(~any(isnan(x),2),:);
    out.scenario=panel_scenarios(x,h,bounds,out.delay,pointLimit,memory);
end
end
