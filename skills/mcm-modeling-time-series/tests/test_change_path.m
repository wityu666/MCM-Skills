function test_change_path
    x=[100*ones(1,504),50*ones(1,168)];
    r=change_path(x,0);
    assert(r.sustained && r.days_used==7 && abs(r.factor-.6)<1e-12);
    assert(max(abs(r.path-.6*r.base_path))<1e-12);
    for weekday=0:6
        a=change_path([42;x(:)],weekday,0);
        assert(a.origin==672 && a.start_weekday==weekday);
        assert(isequal(a.path,a.base_path) && a.mae_penalty_bound==0);
    end
    v=change_path(zeros(672,1),1);
    assert(isnan(v.ratios(3)) && v.days_used==0 && strcmp(v.status,'LIMITED_SUPPORT'));
    assert(all(v.path==0) && all(v.matched_hours==24));
    x(505:511)=NaN;
    r=change_path(x,6);
    assert(r.days_used==6 && r.matched_hours(1)==17 && isnan(r.ratios(1)));
    y=[ones(504,1);ones(168,1)*10];
    r=change_path(y,3);
    assert(r.sustained && r.factor==1.5 && all(r.ratios==2.5));
    assert(r.mae_penalty_bound<=r.mae_penalty_limit+1e-10);
    data=ones(672,1); data(1:168:end)=NaN;
    tests={data,ones(671,1),-ones(672,1),[Inf;ones(671,1)]};
    for j=1:numel(tests)
        thrown=false;
        try
            change_path(tests{j},4);
        catch
            thrown=true;
        end
        assert(thrown);
    end
    disp('PASS two-day changes, paired support, bounded shifts and no silent filling');
end
