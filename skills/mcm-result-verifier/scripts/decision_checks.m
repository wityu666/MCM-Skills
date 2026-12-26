function out = decision_checks(kind,rows,parameter)
%DECISION_CHECKS Equal-cost priority or two-window comparison.
% review: [score,outcome] with unknown NaN. parameter is available slots.
% paired: [unit,period 0/1,sum,count]. parameter is minimum per window.
    narginchk(3,3);
    if ~ischar(kind) || ~isrow(kind) || ~isa(rows,'double') || ...
            ~isreal(rows) || ~ismatrix(rows) || isempty(rows) || ...
            ~isnumeric(parameter) || ~isreal(parameter) || ~isscalar(parameter) || ...
            ~isfinite(parameter) || parameter<0 || parameter~=fix(parameter)
        error('decision:input','Invalid kind, rows or parameter.');
    end
    k = double(parameter);
    switch kind
        case 'review'
            n = size(rows,1);
            if size(rows,2)~=2 || any(~isfinite(rows(:,1))) || k>n
                error('decision:records','Need finite scores and 0 <= k <= n.');
            end
            score = rows(:,1);
            truth = rows(:,2);
            if ~all(truth==0 | truth==1 | isnan(truth))
                error('decision:truth','Use 1, 0 or NaN.');
            end
            cutoff = NaN;
            if k>0
                sorted = sort(score,'descend');
                cutoff = sorted(k);
            end
            hi = score>cutoff;
            tie = score==cutoff;
            take = k-sum(hi);
            frac = take/max(1,sum(tie));
            M = [truth==1 truth==0 isnan(truth)];
            a = sum(M(hi,:),1);
            b = sum(M(tie,:),1);
            z = a+frac*b;
            lower = a(1)+max(0,take-b(2)-b(3));
            upper = a(1)+a(3)+min(take,b(1)+b(3));
            out = struct('n',n,'k',k,'threshold',cutoff,'strictly_above',sum(hi), ...
                'tied',sum(tie),'take_from_tie',take,'expected_positive',z(1), ...
                'expected_negative',z(2),'expected_unknown',z(3), ...
                'expected_yield_bounds',[z(1),z(1)+z(3)],'extreme_yield_bounds',[lower,upper], ...
                'precision_bounds',[NaN NaN],'random_known_hits',k*sum(truth==1)/n);
            if k>0
                out.precision_bounds = [lower,upper]/k;
            end
        case 'paired'
            if k<1 || size(rows,2)~=4 || any(~isfinite(rows(:))) || ...
                    any(~ismember(rows(:,2),[0 1])) || any(rows(:,4)<1) || ...
                    any(rows(:,4)~=fix(rows(:,4))) || any(rows(:,1)~=fix(rows(:,1))) || ...
                    size(unique(rows(:,1:2),'rows'),1)~=size(rows,1) || ...
                    any(abs(rows(:,1))>=flintmax) || sum(rows(:,4))>=flintmax
                error('decision:cells','Invalid or repeated cells.');
            end
            left = rows(rows(:,2)==0,:);
            right = rows(rows(:,2)==1,:);
            [common,i,j] = intersect(left(:,1),right(:,1));
            use = min(left(i,4),right(j,4))>=k;
            n = [sum(left(:,4)),sum(right(:,4))];
            out = struct('records',n,'units',[size(left,1) size(right,1)], ...
                'common',numel(common),'entered',size(right,1)-numel(common), ...
                'exited',size(left,1)-numel(common),'eligible',sum(use), ...
                'raw_change',NaN,'unit_change',NaN,'fixed_change',NaN);
            if all(n>0)
                out.raw_change = sum(right(:,3))/n(2)-sum(left(:,3))/n(1);
            end
            if any(use)
                i = i(use);
                j = j(use);
                diff = right(j,3)./right(j,4)-left(i,3)./left(i,4);
                out.unit_change = mean(diff);
                out.fixed_change = sum(diff.*left(i,4))/sum(left(i,4));
            end
        otherwise
            error('decision:mode','Expected review or paired.');
    end
end
