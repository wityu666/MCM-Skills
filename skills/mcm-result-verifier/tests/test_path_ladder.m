function test_path_ladder
    clock=[repmat([1;2],4,2) kron((0:5:15)',ones(2,1))];
    clock=[clock clock(:,3) clock(:,3)+5];
    target=zeros(8,5);
    alt=target;alt(:,5)=2;
    opts={4+target,1+target,alt};
    labels={'flat','stable','late'};
    keys=clock(:,[1,3]);
    r=path_ladder(clock,target,opts,labels,keys,5,20);
    assert(strcmp(r.choice,'stable') && numel(r.accepted)==2);
    assert(strcmp(r.checks{2}.comparisons{1}.choice,'CANDIDATE'));
    assert(strcmp(r.checks{2}.comparisons{2}.choice,'BASELINE'));
    opts{3}=target;
    r=path_ladder(clock,target,opts,labels,keys,5,20);
    assert(strcmp(r.choice,'late'));
    bad={@()path_ladder(clock,target,opts,labels,keys,5,19), ...
        @()path_ladder(clock,target,opts,labels,keys(1:4,:),5,20), ...
        @()path_ladder(clock,target,opts,{'a','b','b'},keys,5,20)};
    for i=1:numel(bad)
        caught=false;
        try
            bad{i}();
        catch
            caught=true;
        end
        assert(caught);
    end
end
