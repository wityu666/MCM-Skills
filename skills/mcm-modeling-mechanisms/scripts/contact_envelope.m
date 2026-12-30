function out=contact_envelope(apex,curvature,obstacle,footprint,shifts,limits,cells,coupling)
%CONTACT_ENVELOPE Dimensionless inert-load calculation. No safety inference.
    narginchk(7,8);
    if nargin<8, coupling=0; end
    for x={apex,curvature,obstacle,footprint,shifts}
        validateattributes(x{1},{'double'},{'vector','numel',2,'finite','real','nonnegative'});
    end
    validateattributes(limits,{'double'},{'vector','numel',3,'finite','real','positive'});
    validateattributes(cells,{'double'},{'vector','numel',5,'finite','real','nonnegative'});
    validateattributes(coupling,{'double'},{'scalar','finite','real','>=',0,'<=',1});
    lo=apex(1); hi=apex(2); k0=curvature(1); k1=curvature(2);
    assert(lo>0 && hi>=lo && k0>0 && k1>=k0 && all(footprint>0));
    a=obstacle(1); b=obstacle(2); x=footprint(1); y=footprint(2);
    w=limits(1); hmax=limits(2); cap=limits(3);
    s=cells(1); n=cells(2); work=cells(3); force=cells(4); stroke=cells(5);
    assert(s>0 && n>=1 && n<flintmax && floor(n)==n && stroke>0 && stroke<=1 && work<=stroke*force);
    h=s*n;clearance=lo-k1*a*a-b;
    assert(all(isfinite([h,clearance])));
    if h>=lo
        out=struct('status','NO_DESCENDING_CONTACT','feasible',false,'height',h,'clearance',clearance);
        return
    end
    first=sqrt((lo-h)/k1); last=sqrt((hi-h)/k0);
    gap=first-shifts(1)-x/2-a;
    span=last-first+2*shifts(1)+x;
    nx=ceil(span/s); ny=ceil((y+2*shifts(2))/s);
    assert(nx>=1 && ny>=1 && nx*ny*n<flintmax);
    fall=hi-h+coupling/(4*k0);
    residual=h*(work-w*stroke)-w*fall; peak=cap-force/w;
    assert(all(isfinite([first,last,gap,span,fall,residual,peak])));
    labels={'obstacle','offset','height','work','peak'};
    failures=labels([clearance,gap,hmax-h,residual,peak]<0);
    status='PASS'; if ~isempty(failures), status='REJECT'; end
    out=struct('status',status,'feasible',isempty(failures),'failures',{failures}, ...
        'height',h,'clearance',clearance,'first',first,'last',last,'offset_margin',gap, ...
        'span',span,'nx',nx,'ny',ny,'layers',n,'count',nx*ny*n, ...
        'equivalent_fall',fall,'work_margin',residual,'peak_margin',peak);
end
