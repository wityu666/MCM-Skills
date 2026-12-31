function test_coherent_trend()
x=bsxfun(@plus,[1;4;10;20],0:24);
z=coherent_trend(x,41,[-100 100],2);
expected=bsxfun(@plus,x(:,end),10*(1-exp(-(3:43)/10)));
assert(max(max(abs(expected-z.path)))<1e-10);
s=coherent_trend(x(:,[ones(1,12),24*ones(1,13)]),41,[-100 100]);
assert(all(s.weight==0) && isequal(s.path,s.reference.path));
s=coherent_trend([x;-x],16,[-100 100]);
assert(all(s.weight==0));
x(1,:)=6;
z=coherent_trend(x,16,[-100 100]);
assert(z.weight(1)==0 && z.weight(2)>0 && z.weight(2)<1);
y=coherent_trend(4-.3*x(end:-1:1,:),51,[-26 34]);
assert(max(max(abs(4-.3*z.path-y.path(end:-1:1,1:16))))<1e-10);
y=coherent_trend(x,10,[-100 100],6);
assert(max(max(abs(z.path(:,7:end)-y.path)))<1e-10);
y=coherent_trend(x,41,[-100 100],0,.2);
assert(max(y.point_bound)<=.2+1e-12);
fail=false;
try
    coherent_trend(zeros(5,257),5,[0 10]);
catch
    fail=true;
end
assert(fail);
end
