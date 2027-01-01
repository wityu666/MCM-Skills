function out=target_checks(method,varargin)
%TARGET_CHECKS Check a requested calculation, never automatically select it.
% coordinate(mean(x.*partialResidual),mean(x.^2),l1,l2)
% rank(scores,labels), within(x,y), spatial(W,direct,rho), lags(n,r,fitted).
% No distributional guarantee, causal estimate or model selection is implied.
    narginchk(3,5);
    assert(ischar(method) && isrow(method));
    for i=1:numel(varargin)
        validateattributes(varargin{i},{'numeric'},{'nonempty','real','finite','2d'});
        varargin{i}=double(varargin{i});
    end
    a=varargin{1};b=varargin{2};
    switch method
    case 'coordinate'
        assert(nargin==5 && all(cellfun(@isscalar,varargin)));
        l1=varargin{3};l2=varargin{4};
        assert(b>=0 && l1>=0 && l2>=0 && (b>0 || a==0));
        den=b+l2;
        assert(isfinite(den));
        if den==0 && l1==0
            out=struct('status','NONUNIQUE','coefficient',NaN,'kkt',NaN);
            return
        end
        v=0;res=0;
        if abs(a)>l1
            v=sign(a)*(abs(a)-l1)/den;
            res=abs(den*v-a+sign(v)*l1);
            assert(isfinite(v) && v~=0 && isfinite(res));
        end
        out=struct('status','UNIQUE','coefficient',v,'kkt',res);
    case 'rank'
        assert(nargin==3 && isvector(a) && isvector(b) && numel(a)==numel(b));
        assert(all(b(:)==0 | b(:)==1));
        [values,idx]=sort(a(:)); y=b(:);y=y(idx);
        group=cumsum([1;diff(values)~=0]);
        pos=accumarray(group,y);neg=accumarray(group,1-y);
        pairs=sum(pos)*sum(neg);
        assert(pairs<2^52);
        wins=sum(pos.*(cumsum(neg)-neg));ties=sum(pos.*neg);
        prob=NaN;
        if pairs>0,prob=(wins+ties*.5)/pairs;end
        out=struct('pairs',pairs,'wins',wins,'ties',ties,'probability',prob);
    case 'within'
        assert(nargin==3 && isequal(size(a),size(b)) && min(size(a))>=2);
        x=within(a);y=within(b);
        peak=max(abs(x(:)));s='UNIDENTIFIED';v=NaN;
        if peak>128*eps*max(max(abs(a(:))),1e-300)
            w=x/peak;v=sum(w(:).*y(:))/sum(w(:).^2)/peak;
            assert(isfinite(v));s='IDENTIFIED';
        end
        out=struct('status',s,'within_x',x,'within_y',y,'slope',v);
    case 'spatial'
        assert(nargin==4 && isvector(b));n=numel(b);b=b(:);r=varargin{3};
        assert(isscalar(r) && abs(r)<1 && isequal(size(a),[n n]));
        assert(all(a(:)>=0) && all(diag(a)==0) && max(abs(sum(a,2)-1))<=1e-12);
        assert(abs(r)*max(sum(a,2))<1);
        m=eye(n)-r*a;assert(cond(m)<=1e10);
        v=m\b;res=max(abs(m*v-b));
        assert(all(isfinite(v)) && isfinite(res));
        out=struct('response',v,'residual',res);
    case 'lags'
        assert(nargin==4 && isscalar(a) && a==fix(a) && a<2^52);
        d=varargin{3};assert(isscalar(d) && d==fix(d) && d>=0);
        m=numel(b);assert(isvector(b) && d<m && m<a && all(abs(b(:))<=1));
        stat=a*(a+2)*sum(b(:).^2./(a-(1:m)'));
        out=struct('statistic',stat,'df',m-d);
    otherwise
        error('target_checks:method','Select one supported operation.');
    end
end
function v=within(x)
    u=bsxfun(@minus,x,x(:,1));u=bsxfun(@minus,u,u(1,:));
    v=bsxfun(@minus,u,mean(u,2));v=bsxfun(@minus,v,mean(v,1));
    assert(all(isfinite(v(:))));
end
