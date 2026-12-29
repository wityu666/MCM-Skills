function out = physical_limits(mode,varargin)
%PHYSICAL_LIMITS Limited physical baselines. See physical-limits.md.
    if ~ischar(mode) || ~isrow(mode), error('limits:mode','Use a mode name.'); end
    switch mode
        case 'impact'
            narginchk(7,8);
            a=scalar_vector(varargin);
            m=a(1); M=a(2); I=a(3); r=a(4); v=a(5); e=a(6);
            if min([m M I v])<=0 || e<0 || e>1 || (numel(a)>6 && a(7)<=0)
                error('limits:input','Check impact conditions.');
            end
            inv_mass=1/M+r*r/I;
            denom=1/m+inv_mass;
            if ~isfinite(denom) || inv_mass<=0, error('limits:range','Rescale masses.'); end
            J=(1+e)*v/denom;
            energy=0.5*J*J*inv_mass;
            power=NaN;
            if numel(a)>6, power=energy/a(7); end
            out=struct('effective_mass',1/inv_mass,'impulse',J,'ball_after',v-J/m,...
              'body_after',J/M,'angular_after',r*J/I,'transferred_energy',energy,...
              'dissipation',0.5*(1-e*e)*v*v/denom,'mean_power',power);
            if any(~isfinite([1/inv_mass J v-J/m J/M r*J/I energy out.dissipation])) || ...
                    (numel(a)>6 && ~isfinite(power))
                error('limits:range','Rescale impact quantities.');
            end
        case 'pivot'
            narginchk(6,7);
            a=scalar_vector(varargin);
            m=a(1); I=a(2); r=a(3); v=a(4); e=a(5);
            if min([m I v])<=0 || e<0 || e>1 || (numel(a)==6 && a(6)<=0)
                error('limits:input','Check pivot contact conditions.');
            end
            denom=1/m+r*r/I;
            if ~isfinite(denom) || denom<=0, error('limits:range','Rescale pivot inertia.'); end
            J=(1+e)*v/denom;
            omega=J*r/I;
            energy=.5*I*omega*omega;
            power=NaN;
            if numel(a)==6, power=energy/a(6); end
            out=struct('impulse',J,'ball_after',v-J/m,'angular_after',omega,...
              'contact_speed',omega*r,'transferred_energy',energy,...
              'dissipation',.5*(1-e*e)*v*v/denom,'mean_power',power);
            if any(~isfinite([J v-J/m omega r*omega energy out.dissipation])) || ...
                    (numel(a)==6 && ~isfinite(power))
                error('limits:range','Nonfinite collision result.');
            end
        case 'reflection'
            narginchk(7,7);
            a=scalar_vector(varargin(1:5));
            n1=a(1); n2=a(2); theta=a(3); lambda=a(4); sigma=a(5); pol=varargin{6};
            if min([n1 n2 lambda])<=0 || theta<0 || theta>=pi/2 || sigma<0 || ...
                    ~ischar(pol) || ~isrow(pol) || ~any(strcmp(pol,{'TE','TM'}))
                error('limits:input','Check interface parameters.');
            end
            ratio=n1/n2; c=cos(theta); s=ratio*sin(theta);
            if ~isfinite(ratio), error('limits:range','Rescale indices.'); end
            if n1==n2
                R=0;
            elseif s>=1
                R=1;
            else
                ct=sqrt((1-s)*(1+s));
                if strcmp(pol,'TE'), p=ratio*c; q=ct; else, p=c; q=ratio*ct; end
                R=((p-q)/(p+q))^2;
            end
            g=4*pi*sigma*c/lambda;
            if ~isfinite(g) || ~isfinite(R), error('limits:range','Rescale inputs.'); end
            out=struct('smooth_power',R,'coherent_power',R*exp(-g*g),'roughness_phase',g);
        case 'coast'
            narginchk(5,8);
            z=varargin{1}; seeds=varargin{2}; a=scalar_vector(varargin(3:4));
            h=a(1); area=a(2); valid=true(size(z)); nbor=4;
            if nargin>=6, valid=varargin{5}; end
            if nargin>=7, nbor=scalar_vector(varargin(6)); end
            equality=false;
            if nargin==8, equality=varargin{7}; end
            if ~isnumeric(z) || ~isreal(z) || isempty(z) || ~ismatrix(z) || ...
                    ~islogical(valid) || ~islogical(seeds) || ~isequal(size(z),size(valid),size(seeds)) || ...
                    area<=0 || ~ismember(nbor,[4 8]) || ~any(seeds(:)) || any(~isfinite(z(valid))) || ...
                    any(~valid(seeds)) || ~islogical(equality) || ~isscalar(equality)
                error('limits:input','Check elevations, ocean cells and area.');
            end
            z=double(z); wet=valid & z<h; conn=seeds;
            if equality, wet=valid & z<=h; end
            if any(~wet(seeds)),error('limits:input','Invalid ocean seeds.');end
            offsets=[1 0;-1 0;0 1;0 -1];
            if nbor==8, offsets=[offsets;1 1;1 -1;-1 1;-1 -1]; end
            queue=zeros(numel(z),1); last=nnz(seeds); queue(1:last)=find(seeds);
            head=1;
            while head<=last
                [u,v]=ind2sub(size(z),queue(head)); head=head+1;
                for k=1:size(offsets,1)
                    i=u+offsets(k,1); j=v+offsets(k,2);
                    if i>0 && j>0 && i<=size(z,1) && j<=size(z,2) && wet(i,j) && ~conn(i,j)
                        last=last+1; conn(i,j)=true; queue(last)=sub2ind(size(z),i,j);
                    end
                end
            end
            land=conn & ~seeds;
            depth=zeros(size(z)); depth(~valid)=NaN; depth(conn)=h-z(conn);
            out=struct('area',area*nnz(land),'isolated_area',area*nnz(wet & ~conn),...
                'volume',area*sum(depth(land)),'connected',conn,'depth',depth);
            if any(~isfinite([out.area out.isolated_area out.volume]))
                error('limits:range','Rescale grid.');
            end
        case 'erosion'
            narginchk(6,6);
            force=varargin{1}; dt=varargin{2}; a=scalar_vector(varargin(3:5));
            limit=a(1); k=a(2); d=a(3);
            if ~isnumeric(force) || ~isnumeric(dt) || ~isreal(force) || ~isreal(dt) || ...
                    ~isvector(force) || ~isvector(dt) || isempty(dt) || numel(force)~=numel(dt) || ...
                    any(~isfinite(force(:))) || any(~isfinite(dt(:))) || any(force(:)<0) || ...
                    any(dt(:)<=0) || limit<0 || k<0 || d<=0
                error('limits:input','Check loads and threshold.');
            end
            force=double(force); dt=double(dt);
            t=0; lost=0; failed=false;
            for j=1:numel(force)
                rate=k*max(0,force(j)-limit);
                if ~isfinite(rate), error('limits:range','Rescale load.'); end
                if rate>0 && rate*dt(j)>=d-lost
                    t=t+(d-lost)/rate; lost=d; failed=true; break
                end
                t=t+dt(j); lost=lost+rate*dt(j);
            end
            if any(~isfinite([t lost])), error('limits:range','Rescale time.'); end
            out=struct('elapsed',t,'loss',lost,'failed',failed);
        otherwise
            error('limits:mode','Unknown mode.');
    end
end

function a=scalar_vector(values)
    a=zeros(1,numel(values));
    for j=1:numel(values)
        v=values{j};
        if ~isnumeric(v) || ~isreal(v) || ~isscalar(v) || ~isfinite(v)
            error('limits:number','Expected a finite real scalar.');
        end
        a(j)=double(v);
    end
end
