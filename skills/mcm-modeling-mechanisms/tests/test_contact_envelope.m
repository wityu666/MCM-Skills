function test_contact_envelope
    args={[7 8],[.1 .2],[.5 6],[1 1],[.5 .5],[1 8 4],[.5 10 1.6 3 .6]};
    a=contact_envelope(args{:});
    assert(a.feasible && abs(a.work_margin-2)<1e-10 && a.count==360);
    b=contact_envelope(args{:},1);
    assert(~b.feasible && strcmp(b.failures{1},'work'));
    args{7}(2)=14;
    a=contact_envelope(args{:});assert(strcmp(a.status,'NO_DESCENDING_CONTACT'));
    args{2}=[0 1]; failed=false;
    try
        contact_envelope(args{:});
    catch
        failed=true;
    end
    assert(failed);
end
