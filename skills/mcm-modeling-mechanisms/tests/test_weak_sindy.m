function test_weak_sindy
% Independent analytic checks for scalar and coupled dynamics.
for power = [1 1.3]
    t = 6*linspace(0,1,401)'.^power;
    x = 2*exp(-.35*t);
    out = weak_sindy(t,x,[ones(size(x)),x,x.^2],61,10,.005);
    assert(norm(out.coefficients-[0;-.35;0],inf) < 2e-5);
    assert(abs(3*exp(8*out.coefficients(2))-3*exp(-.35*8)) < 4e-5);
end
t = linspace(0,9,501)';
x = [sin(t),cos(t)];
out = weak_sindy(t,x,x.*[1000,.01],61,5,.001);
assert(norm(out.coefficients-[0,-.001;100,0],inf) < .001);
failed = false;
try
    weak_sindy(t,x,[t,2*t],61,5,.001);
catch err
    failed = strcmp(err.identifier,'weak_sindy:rank');
end
assert(failed);
fprintf('WEAK_SINDY_CASES_OK\n');
end
