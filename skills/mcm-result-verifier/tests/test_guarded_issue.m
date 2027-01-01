function test_guarded_issue()
    unit=repmat((1:3)',4,1);t=kron((0:6:18)',ones(3,1));
    clock=[unit unit t t-1 t+6];
    plan=[clock(:,[1 2 3 5]); 1 1 24 30; 2 2 24 30; 3 3 24 30];
    truth=zeros(12,6);
    paths={4+truth,2+truth,1+truth}; names={'fallback','strong','new'};
    cur=[(1:3)' (1:3)' 25*ones(3,1)]; u=ones(3,6);
    proposed={10*u,8*u,9*u};
    p=guarded_issue(clock,truth,paths,names,plan,cur,proposed,6,25);
    assert(strcmp(p.choice,'new') && strcmp(p.status,'PASS') && all(p.selected(:)==9));
    assert(p.pending==3 && p.planned==15 && isequal(p.future_steps,[26 31]));
    paths{3}(:,6)=2.5;
    p=guarded_issue(clock,truth,paths,names,plan,cur,proposed,6,25);
    assert(strcmp(p.choice,'fallback') && strcmp(p.status,'RETAIN') && all(p.selected(:)==10));
    paths{3}=1+truth;
    q=guarded_issue(clock,truth,paths,names,[plan;4 4 19 25],cur,proposed,6,25);
    assert(strcmp(q.status,'UNSCORED') && isequal(q.audit.missing_records,[4 19]));
    a=guarded_issue(clock,truth,paths,names,plan,cur,{10*u,[],9*u},6,25);
    assert(strcmp(a.status,'UNSCORED') && strcmp(a.audit.status,'PASS') && all(a.selected(:)==10));
    e=guarded_issue(zeros(0,5),zeros(0,6),{[],[],[]},names,plan(end-2:end,:),cur,proposed,6,25);
    assert(strcmp(e.status,'UNSCORED') && e.pending==3);
    late=clock; late(1,5)=26;
    bad={@() guarded_issue(late,truth,paths,names,plan,cur,proposed,6,25), ...
        @() guarded_issue(clock,truth,paths,names,plan,cur,{[],u,u},6,25), ...
        @() guarded_issue(clock,truth,paths,names,plan,cur+1,proposed,6,25), ...
        @() guarded_issue(clock,truth,paths,names,[plan;1 1 24 30],cur,proposed,6,25), ...
        @() guarded_issue(clock,truth,paths,names,plan,cur,{10*u,u+NaN,9*u},6,25), ...
        @() guarded_issue(clock,truth,paths,names,plan,cur,proposed,6,25,3,false)};
    for j=1:numel(bad)
        failed=false;
        try
            bad{j}();
        catch
            failed=true;
        end
        assert(failed);
    end
end
