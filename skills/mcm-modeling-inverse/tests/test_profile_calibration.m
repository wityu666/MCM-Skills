function test_profile_calibration()
x=linspace(0.1,4,30)'; s=ones(size(x));
f={x.^1.24,-expm1(-1.24*x),exp(-1.24*x),exp(-.5*(x/1.24).^2),sin(x*1.24)};
names={'power','rise','decay','gaussian','sine'};
for j=1:numel(names)
    y=.7+2.1*f{j};
    z=profile_calibration(x,y,names{j},[.2 2.3],[-1 2],[.2 5],s,.001,[1,2,5],51);
    assert(max(abs(z.parameters-[.7;2.1;1.24]))<1e-6 && z.rank==3 && z.dof==27);
    assert(z.rss<1e-12 && strcmp(z.status,'INTERIOR'));
    assert(all(z.upper>=z.predictions) && all(z.lower<=z.predictions));
    assert(isequal(z.outside,[false;false;true]));
end
u=ones(10,1);
a=profile_calibration(u,4*u,'power',[.1 3],[0 5],[1 6],u,0,[1,2]);
assert(a.rank==1 && isempty(a.scaled_condition) && any(strcmp(a.flags,'FLAT')));
assert(a.upper(2)-a.lower(2)>19 && abs(a.upper(1)-4)<1e-10);
x=(1:17)'; y=2*sin(.88*x);
b=profile_calibration(x,y,'sine',[.05 9],[0 0],[.01 8],ones(size(x)),.001,[],601);
assert(size(b.shape_components,1)==2 && any(strcmp(b.flags,'MULTIPLE_COMPONENTS')));
x=linspace(1,2,14); y=7+8*x.^3;
g=profile_calibration(x,y,'power',[1 2],[0 1],[0 1],ones(size(x)),1,3);
assert(isequal(g.parameters,[1;1;2]) && numel(g.active)==3);
passed=0;
bad={[-1 1],[0 1],[2 2],[2 1],[1 NaN],[1 inf]};
for invalid=bad
    try
        profile_calibration(x,y,'power',invalid{1},[0 1],[0 1],ones(size(x)),.1);
    catch
        passed=passed+1;
    end
end
assert(passed==numel(bad));
end
