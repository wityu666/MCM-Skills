function out = forecast_scores(kind, actual, prediction, parameter)
% Matched forecast checks. NaN means a statistic has no denominator.
% composition: n-by-d probability matrices in the same class order.
% intervals: column y, [lower, upper], miscoverage in (0,1).
% classes: two columns of integer IDs in 1..K, parameter = K.
validateattributes(actual,{'numeric'},{'real','finite','2d'});
validateattributes(prediction,{'numeric'},{'real','finite','2d'});
y = double(actual); p = double(prediction); n = size(y,1);
assert(size(p,1)==n,'Missing evaluation pairs.');
switch kind
    case 'composition'
        assert(isequal(size(y),size(p)) && size(y,2)>=2,'Mismatched composition shape.');
        v = [y;p];
        assert(all(v(:)>=0 & v(:)<=1) && all(abs(sum(v,2)-1)<=1e-10), ...
            'Simplex rows in matching class order required.');
        if n==0
            out = struct('n',0,'mean_tv',NaN,'category_mae',NaN(1,size(y,2)));
        else
            out = struct('n',n,'mean_tv',mean(sum(abs(y-p),2))/2,'category_mae',mean(abs(y-p),1));
        end
    case 'intervals'
        validateattributes(parameter,{'numeric'},{'scalar','real','finite','>',0,'<',1});
        assert(size(y,2)==1 && size(p,2)==2,'Use a column of targets and two endpoints.');
        w = p(:,2)-p(:,1);
        assert(all(w>=0),'Crossed endpoints.');
        miss = max([p(:,1)-y,y-p(:,2),zeros(n,1)],[],2);
        penalty = w+(2/double(parameter))*miss;
        assert(all(isfinite(penalty)),'Nonfinite score.');
        if n==0
            out = struct('n',0,'hits',0,'coverage',NaN,'width',NaN,'interval_score',NaN);
        else
            out = struct('n',n,'hits',sum(miss==0),'coverage',sum(miss==0)/n, ...
                'width',mean(w),'interval_score',mean(penalty));
        end
    case 'classes'
        validateattributes(parameter,{'numeric'},{'scalar','real','finite','integer','>=',2});
        k = double(parameter);
        assert(size(y,2)==1 && size(p,2)==1,'Use column vectors of class indices.');
        v = [y;p];
        assert(all(v==fix(v) & v>=1 & v<=k),'Invalid class index.');
        a = accumarray([y,p],ones(n,1),[k,k]);
        recall = diag(a)./sum(a,2);
        present = ~isnan(recall);
        out = struct('n',n,'hits',trace(a),'accuracy',trace(a)/n,'confusion',a, ...
            'recall',recall,'observed_classes',sum(present), ...
            'balanced_observed',mean(recall(present)),'balanced_all',mean(recall));
    otherwise
        error('forecast_scores:kind','Unknown scoring mode.');
end
end
