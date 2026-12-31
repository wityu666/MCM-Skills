function out=cohort_scores(clock,outcomes,baseline,candidate,roster,development,scoredAt,minimum,tolerance)
%COHORT_SCORES Matched multiclass Brier comparison on held units.
% Clock columns: unit, group, origin, last feature/fit, target end, label release.
% One-based class labels. Keep every registered unit and date.
narginchk(7,9);
if nargin<8, minimum=3; end
if nargin<9, tolerance=0; end
validateattributes(baseline,{'double'},{'real','finite','2d','nonempty','>=',0,'<=',1});
[n,k]=size(baseline);
validateattributes(candidate,{'double'},{'real','finite','size',[n,k],'>=',0,'<=',1});
for item={clock,roster,development,scoredAt,minimum}
    validateattributes(item{1},{'double'},{'real','integer','finite','nonempty','>',-2^50,'<',2^50});
end
validateattributes(minimum,{'double'},{'scalar','>=',3});
validateattributes(scoredAt,{'double'},{'scalar'});
validateattributes(tolerance,{'double'},{'real','finite','scalar','nonnegative'});
validateattributes(outcomes,{'double'},{'real','finite','vector','integer','numel',n,'>=',1,'<=',k});
if k<2 || ~isequal(size(clock),[n,6]) || ~isequal(size(roster),[n,2]) || ~isvector(development)
    error('cohort_scores:shape','Match unit, key and class dimensions.');
end
if any(abs(sum(baseline,2)-1)>1e-10) || any(abs(sum(candidate,2)-1)>1e-10)
    error('cohort_scores:probabilities','Rows must sum to one.');
end
unit=clock(:,1); group=clock(:,2); t=clock(:,3); latest=clock(:,4);
finish=clock(:,5); known=clock(:,6); dates=unique(t); pairs=[unit,t];
if any(latest>t | t>=finish | finish>known | known>scoredAt) || ...
        numel(unique(finish-t))~=1 || any(diff(dates)<finish(1)-t(1))
    error('cohort_scores:time','Check features, observation windows and label release times.');
end
if ~isempty(intersect(development,unit)) || numel(unique(development))~=numel(development) || ...
        size(unique(pairs,'rows'),1)~=n || ~isequal(sortrows(pairs),sortrows(roster)) || ...
        size(unique([unit,group],'rows'),1)~=numel(unique(unit))
    error('cohort_scores:keys','Check roster, grouping or fit/test contamination.');
end
y=outcomes(:); ref=baseline; alt=candidate; index=sub2ind([n k],(1:n)',y);
ref(index)=ref(index)-1;alt(index)=alt(index)-1;
b=sum(ref.^2,2);a=sum(alt.^2,2);delta=b-a;
[~,~,dt]=unique(t);[~,~,id]=unique(unit);
g=accumarray(dt,delta,[],@mean);omit=NaN;
if numel(g)>1, [~,j]=max(g);v=g;v(j)=[];omit=mean(v);end
values=struct('date',mean(g),'row',mean(delta),'unit',mean(accumarray(id,delta,[],@mean)),...
    'without_date',omit,'without_unit',drop(id,dt,delta),'without_group',drop(group,dt,delta));
names=fieldnames(values);fail={};
for i=1:numel(names)
    v=values.(names{i});
    if isnan(v) || v<=tolerance, fail{end+1}=names{i}; end %#ok<AGROW>
end
if numel(dates)<minimum, fail{end+1}='few_dates'; end
status='CONSISTENT_GAIN';
if ~isempty(fail), status='RETAIN'; end
counts=accumarray(y,1,[k 1]);
out=struct('n',n,'units',numel(unique(unit)),'origins',dates,'horizon',finish(1)-t(1),...
    'classes',counts,'baseline_loss',mean(accumarray(dt,b,[],@mean)),...
    'candidate_loss',mean(accumarray(dt,a,[],@mean)),'baseline_by_row',b,'candidate_by_row',a,...
    'gains',values,'gain_by_date',g,'wins',sum(g>tolerance),'failures',{fail},...
    'observed_share',counts/n,'forecast_share',mean(candidate,1)','status',status);
end
function out=drop(g,t,x)
groups=unique(g);out=NaN;
if numel(groups)<2, return; end
w=zeros(numel(groups),1);
for i=1:numel(groups)
    keep=g~=groups(i);
    if numel(unique(t(keep)))~=max(t),return;end
    w(i)=mean(accumarray(t(keep),x(keep),[],@mean));
end
out=min(w);
end
