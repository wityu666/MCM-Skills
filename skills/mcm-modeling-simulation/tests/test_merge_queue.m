function test_merge_queue
    a=[8 8;zeros(3,2)];cap=10*ones(4,2);svc=repmat([2 10],4,1);
    r=merge_queue(a,cap,eye(2),svc,[0 0]);
    assert(isequal(r.pending,[12;8;4;0]));
    z=merge_queue(a,cap,eye(2),svc,[0 0],'separate');
    assert(isequal(z.pending,[6;4;2;0]));
    d=deadline_limit([1 4],[20 2],2);
    assert(d.limit==.5 && d.critical_start==1);
    e=deadline_limit([0 0],[1 2],2);
    assert(isnan(e.limit));
    d=deadline_limit([0 1],[1 2],1);
    assert(strcmp(d.status,'LATE_ARRIVAL'));
    fprintf('PASS bottleneck, bypass, late demand and movement separation\n');
end
