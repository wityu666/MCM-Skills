function test_rational_calibration()
x=linspace(-.9,1,31)';p=[1 .7 -.6 .3 -.4 .3 .15];
y=polyval(fliplr(p(1:4)),x)./polyval(fliplr([1 p(5:7)]),x);
s=linspace(.9,1.1,31)';
a=rational_calibration(x,y,[p*.8;p*1.3],s,[.5,1.4]);
assert(max(abs(a.parameters-p'))<1e-6 && a.dof==24 && a.rank==7);
assert(isequal(a.support.outside,[false;true]) && ~isempty(a.predictions));
b=rational_calibration(x,y,[p*.8;p*1.3],s,[-15.,.1]);
assert(isequal(a.parameters,b.parameters) && isempty(b.predictions));
assert(any(strcmp(b.flags,'POLE_RISK')));
q=rational_calibration(x,ones(size(x)),[1,0,0,0,0,0,0],s);
assert(q.rank<7 && isempty(q.standard_errors));
x=[0 8 16 24 32 40 41 42 51 52 53 61 69 77];
g=support_gaps([x 0 77],[0 16 45 51 78]);
assert(g.distinct==14 && g.wide(3) && g.local_typical(3)==1 && ~any(g.global_gap));
assert(isequal(g.outside,[false;false;false;false;true]));
z=support_gaps([1 1 1],[.1 1]);
assert(isempty(z.typical) && ~any(z.wide));
bad=false;
try
    rational_calibration(ones(8,1),ones(8,1),p,ones(8,1));
catch
    bad=true;
end
assert(bad);
end
