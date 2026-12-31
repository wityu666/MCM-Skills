function test_panel_scenarios()
x=bsxfun(@plus,(1:19)',.25*(0:23));
for m=[15 50]
    z=panel_scenarios(x,41,[0 100],3,[],m);
    target=bsxfun(@plus,x(:,end),.25*m*(1-exp(-(4:44)/m)));
    assert(max(max(abs(target-z.path)))<1e-10);
    assert(min(z.trend_weight)>.999);
end
x=[zeros(1,14),ones(1,11)*9;ones(1,14)*10,ones(1,11)*5;ones(1,25)*3];
z=panel_scenarios(x,41,[-30 30]);
assert(max(z.trend_weight)==0 && max(z.pooling_weight)==0);
assert(max(max(abs(z.path-repmat(x(:,end),1,41))))<1e-12);
x=reshape(sin(1:175),7,25);
r=panel_scenarios(x,16,[-3 3]); s=panel_scenarios(x,7,[-3 3],9);
assert(max(max(abs(r.path(:,10:end)-s.path)))<1e-12);
r=panel_scenarios(x,18,[-3 3],0,.02);
assert(max(r.point_bound)<.02000001);
a=1960:1984; ids={'a','b','c','d','e','f','g'};
x(1,7)=NaN;x(2,23)=Inf;
y=issue_scenarios(a,x,a+1,ids,1982,18,16,1960,[-20 20]);
assert(y.delay==1 && isequal(y.missing,{'a'}) && size(y.scenario.path,1)==6);
x(:,23:end)=900;
w=issue_scenarios(a,x,a+1,ids,1982,18,16,1960,[-20 20]);
assert(isequal(w.scenario.path,y.scenario.path));
rel=a+1;rel(15)=1983;
p=issue_scenarios(a,x,rel,ids,1982,18,16,1960,[-20 20]);
assert(strcmp('PUBLICATION_GAP',p.reason) && isempty(p.scenario));
end
