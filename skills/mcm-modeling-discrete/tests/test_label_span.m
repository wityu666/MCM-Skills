function test_label_span()
g=[0 0 0 0;0 0 1 1;0 1 0 2;0 1 2 0];
v=label_span(g,1);
assert(strcmp(v.status,'BOUNDED') && v.lower==3 && v.upper==4);
w=label_span(g);
assert(w.upper==3 && w.lower==3 && w.min_slack>=0);
for a=0:3
    for b=0:3
        for c=0:3
            r=label_span([0 a b;a 0 c;b c 0]);
            % For three sites the best endpoint pair has a feasible
            % third site whenever both consecutive gaps fit inside it.
            bound=1+min([max(a,b+c),max(b,a+c),max(c,a+b)]);
            assert(r.upper==bound && r.lower==bound && r.min_slack>=0);
        end
    end
end
a=label_span([0 11;11 0]);
assert(a.used==2 && a.upper==12);
z=periodic_check([1 2;2 1],[0 1 1;1 0 1;-1 0 1]);
assert(z.checked==12 && z.valid);
z=periodic_check([1 2 1],[0 1 1]);
assert(z.violations==1 && isequal(z.first,[1 3 0 1 1 0]));
bad=false;
try
    label_span([0 2;0 0]);
catch
    bad=true;
end
assert(bad);
end
