function test_gapped_hours
    x=cos((1:672)/6)+3;
    x(1:33)=NaN;
    r=gapped_hours(x,0,.5);
    assert(r.missing==33 && sum(r.support)==639 && numel(r.path)==48);
    a=phase_reversion(x);
    assert(max(abs(r.reference-a.path))<1e-11);
    z=gapped_hours(x,[],0);
    assert(max(abs(z.reference-z.path))<1e-11);
    assert(r.mae_penalty_bound<=r.mae_penalty_limit+1e-11);
    s=gapped_hours(zeros(1,672));
    assert(s.scale==0 && all(s.path==0));
    v=1:672; v(1:24:end)=NaN; x(34)=NaN;
    bad={@()gapped_hours(v),@()gapped_hours(x),@()gapped_hours(1:671), ...
         @()gapped_hours([1:671 NaN]),@()gapped_hours(1:672,4),@()gapped_hours(1:672,0,-2)};
    for i=1:numel(bad)
        refused=false;
        try
            bad{i}();
        catch
            refused=true;
        end
        assert(refused);
    end
end
