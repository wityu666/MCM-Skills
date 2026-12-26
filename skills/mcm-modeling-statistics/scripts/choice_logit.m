function out=choice_logit(X,sizes,chosen,ridge,tolerance,max_steps)
%CHOICE_LOGIT Ridge conditional logit for variable-size choice sets.
% Rows of each set must be contiguous. chosen is a 0/1 vector, one per row.
% For prediction only supply [] as chosen and the coefficient vector as ridge.
    narginchk(3,6);
    if nargin<4, ridge=1; end
    if nargin<5, tolerance=1e-8; end
    if nargin<6, max_steps=100; end
    if ~realvec(sizes) || any(sizes(:)<2 | sizes(:)~=floor(sizes(:))) || ...
            ~isnumeric(X) || ~isreal(X) || ~ismatrix(X) || isempty(X) || ...
            any(~isfinite(X(:))) || sum(double(sizes(:)))~=size(X,1)
        error('choice_logit:sets','Invalid choice sets or design.');
    end
    s=double(sizes(:)); start=cumsum(s)-s+1; n=numel(s); m=size(X,1);
    idx=repelem((1:n)',s); idx=idx(:); x=double(X); x=x-x(start(idx),:);
    if isempty(chosen)
        if nargin~=4 || ~realvec(ridge) || numel(ridge)~=size(x,2)
            error('choice_logit:predict','Supply a coefficient vector for prediction.');
        end
        [lp,p]=evaluate(x,idx,double(ridge(:)));
        out=struct('log_probabilities',lp,'probabilities',p);
        return
    end
    if ~(realvec(chosen) || (islogical(chosen) && isvector(chosen))) || numel(chosen)~=m || ...
            any(chosen(:)~=0 & chosen(:)~=1) || any(accumarray(idx,double(chosen(:)))~=1) || ...
            ~positive(ridge) || ~positive(tolerance) || ~positive(max_steps) || max_steps~=fix(max_steps)
        error('choice_logit:inputs','One choice per set and positive fit settings required.');
    end
    y=double(chosen(:)); lambda=double(ridge); beta=zeros(size(x,2),1);
    pool=sparse(idx,(1:m)',1,n,m);
    for k=0:max_steps
        [lp,p]=evaluate(x,idx,beta);
        v=-y'*lp+(lambda/2)*(beta'*beta);
        g=x'*(p-y)+lambda*beta;
        if ~isfinite(v) || any(~isfinite(g)), error('choice_logit:scale','Rescale inputs.'); end
        if norm(g,inf)<=tolerance
            out=struct('beta',beta,'probabilities',p,'objective',v,'steps',k,'gradient_norm',norm(g,inf));
            return
        end
        if k==max_steps, break; end
        mu=pool*bsxfun(@times,x,p);
        centered=x-mu(idx,:);
        H=centered'*bsxfun(@times,centered,p)+lambda*eye(numel(beta));
        direction=H\g;
        alpha=1; ok=false;
        for j=1:50
            trial=beta-alpha*direction;
            trial_lp=evaluate(x,idx,trial);
            cost=-y'*trial_lp+(lambda/2)*(trial'*trial);
            if cost<=v-1e-4*alpha*(direction'*g)+8*eps*max(1,v)
                beta=trial; ok=true; break
            end
            alpha=alpha/2;
        end
        if ~ok, error('choice_logit:line','Line search failed.'); end
    end
    error('choice_logit:convergence','Gradient did not converge.');
end
function ok=realvec(v)
    ok=isnumeric(v) && isreal(v) && isvector(v) && all(isfinite(v(:)));
end
function ok=positive(v)
    ok=realvec(v) && isscalar(v) && v>0;
end
function [lp,p]=evaluate(x,idx,beta)
    eta=x*beta; high=accumarray(idx,eta,[],@max);
    center=eta-high(idx); mass=accumarray(idx,exp(center));
    lp=center-log(mass(idx)); p=exp(lp);
    if any(~isfinite(lp)), error('choice_logit:scale','Rescale features.'); end
end
