function out=storage_chain(discharge,storage,stage,inputs,duration,side,lag,initial,sideInitial)
%STORAGE_CHAIN Implicit rating-table routing. One optional delayed side store per reach.
% Rows of inputs are time steps. Rate grid starts at zero. No extrapolation.
narginchk(5,9);
if nargin<6, side=[]; end
if nargin<7, lag=[]; end
if nargin<8, initial=[]; end
if nargin<9, sideInitial=[]; end
validateattributes(discharge,{'numeric'},{'real','finite','vector','nonnegative','nonempty'});
validateattributes(inputs,{'numeric'},{'real','finite','2d','nonnegative','nonempty'});
[steps,n]=size(inputs); m=numel(discharge);
validateattributes(storage,{'numeric'},{'real','finite','nonnegative','size',[n,m]});
validateattributes(stage,{'numeric'},{'real','finite','size',[n,m]});
validateattributes(duration,{'numeric'},{'real','finite','positive','vector','numel',steps});
if xor(isempty(side),isempty(lag)) || (isempty(side) && ~isempty(sideInitial))
    error('storage_chain:branch','Side table and lag are required together.');
end
if isempty(side), side=zeros(n,m);lag=zeros(n,1); end
if isempty(initial), initial=zeros(n,1); end
validateattributes(side,{'numeric'},{'real','finite','nonnegative','size',[n,m]});
validateattributes(lag,{'numeric'},{'real','finite','nonnegative','vector','numel',n});
validateattributes(initial,{'numeric'},{'real','finite','nonnegative','vector','numel',n});
grid=double(discharge(:))'; v=double(storage); h=double(stage);
branch=double(side); tau=double(lag(:)); src=double(inputs); dt=double(duration(:));
if m<2 || grid(1)~=0 || any(diff(grid)<=0) || any(v(:,1)) || any(branch(:,1)) || ...
        any(any(diff(v,1,2)<=0)) || any(any(diff(h,1,2)<=0)) || any(any(diff(branch,1,2)<0)) || ...
        any(initial(:)>grid(end)) || any(any(~isfinite(diff(h,1,2))))
    error('storage_chain:rating','Check monotonicity, origins, units and range.');
end
q=zeros(steps+1,n);r=q;s=q;z=q; local=zeros(steps,n);
q(1,:)=double(initial(:))';
for i=1:n
    s(1,i)=interp1(grid,v(i,:),q(1,i));
    z(1,i)=interp1(grid,h(i,:),q(1,i));
    r(1,i)=interp1(grid,branch(i,:),q(1,i));
end
if ~isempty(sideInitial)
    validateattributes(sideInitial,{'numeric'},{'real','finite','nonnegative','vector','numel',n});
    if any(double(sideInitial(:))>branch(:,end))
        error('storage_chain:side','Initial side storage outside table.');
    end
    r(1,:)=double(sideInitial(:))';
end
for j=1:steps
    carry=0;step=dt(j); lagged=step+tau;
    if any(~isfinite(lagged)), error('storage_chain:time','Rescale time.'); end
    beta=step./lagged;
    for i=1:n
        feed=carry+src(j,i);
        rhs=s(j,i)+step*feed+beta(i)*r(j,i);
        knots=v(i,:)+step*grid+beta(i)*branch(i,:);
        if ~isfinite(rhs) || any(~isfinite(knots)) || rhs>knots(end) || any(diff(knots)<=0)
            error('storage_chain:range','Table exhausted or ill-conditioned at step %d, reach %d.',j,i);
        end
        k=max(1,find(knots>=rhs,1)-1);
        w=(rhs-knots(k))/(knots(k+1)-knots(k));
        values=[grid;v(i,:);h(i,:);branch(i,:)];
        state=(1-w)*values(:,k)+w*values(:,k+1);
        carry=state(1); q(j+1,i)=carry;s(j+1,i)=state(2);z(j+1,i)=state(3);
        r(j+1,i)=(1-beta(i))*r(j,i)+beta(i)*state(4);
        local(j,i)=(s(j+1,i)-s(j,i))+(r(j+1,i)-r(j,i))-step*(feed-carry);
    end
end
total=sum(s+r,2); incoming=cumsum(dt.*sum(src,2));
outgoing=cumsum(dt.*q(2:end,end));
gap=total(2:end)-total(1)-incoming+outgoing;time=[0;cumsum(dt)];
if any(diff(time)<=0) || any(~isfinite([time;q(:);s(:);r(:);z(:);total;incoming;outgoing;gap;local(:)]))
    error('storage_chain:result','Nonfinite or unresolved step. Rescale inputs.');
end
out=struct('status','CONDITIONAL','time',time,'outflow',q,'stage',z,'storage',s,...
    'side_storage',r,'local_residual',local,'total',total,'residual',gap,...
    'cumulative_input',incoming,'cumulative_output',outgoing);
end
