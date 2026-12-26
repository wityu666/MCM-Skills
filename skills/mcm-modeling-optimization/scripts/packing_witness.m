function out=packing_witness(box,items,gap,wall,tol)
%PACKING_WITNESS Axis-aligned rounded rectangles [cx cy spanX spanY radius].
% Constrain edge gaps in a box [length width]. No optimality is implied.
    narginchk(2,5);
    if nargin<3, gap=0; end
    if nargin<4, wall=0; end
    if nargin<5, tol=0; end
    if ~valid(box) || ~isvector(box) || numel(box)~=2 || min(box)<=0 || ...
            ~valid(items) || ~ismatrix(items) || size(items,2)~=5 || ...
            ~valid(gap) || ~isscalar(gap) || gap<0 || ~valid(wall) || ~isscalar(wall) || ...
            wall<0 || ~valid(tol) || ~isscalar(tol) || tol<0
        error('packing_witness:input','Invalid container, item data or clearance.');
    end
    z=double(items); box=double(box); gap=double(gap); wall=double(wall); tol=double(tol);
    n=size(z,1);
    if any(min(z(:,3:4),[],2)<=0 | z(:,5)<0 | z(:,5)>min(z(:,3:4),[],2)/2)
        error('packing_witness:shape','Invalid dimensions or corner radius.');
    end
    ax=z(:,3)/2; ay=z(:,4)/2; r=z(:,5);
    d=min([z(:,1)-ax,box(1)-z(:,1)-ax,z(:,2)-ay,box(2)-z(:,2)-ay],[],2)-wall;
    if any(~isfinite(d)), error('packing_witness:range','Rescale coordinates.'); end
    [w,idx]=min(d); best=[]; pair=[];
    for i=1:n-1
        for j=i+1:n
            dx=abs(z(i,1)-z(j,1))-(ax(i)-r(i))-(ax(j)-r(j));
            dy=abs(z(i,2)-z(j,2))-(ay(i)-r(i))-(ay(j)-r(j));
            v=hypot(max(dx,0),max(dy,0))+min(max(dx,dy),0)-r(i)-r(j)-gap;
            if ~isfinite(v), error('packing_witness:range','Rescale coordinates.'); end
            if isempty(best) || v<best
                best=v; pair=[i j];
            end
        end
    end
    ok=(isempty(w) || w>=-tol) && (isempty(best) || best>=-tol);
    out=struct('feasible',ok,'count',n,'wall_margin',w,'limiting_item',idx,...
               'pair_margin',best,'limiting_pair',pair);
end
function ok=valid(v)
    ok=isreal(v) && isnumeric(v) && all(isfinite(v(:)));
end
