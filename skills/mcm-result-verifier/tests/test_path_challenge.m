function test_path_challenge
    unit=repmat((1:3)',4,1);
    t=kron((0:6:18)',ones(3,1));
    clock=[unit unit t t t+6];
    truth=zeros(12,6);
    paths={5+truth,1+truth,1.5+truth};
    ids={'flat','recent','adaptive'};
    roster=clock(:,[1 3]);
    q=path_challenge(clock,truth,paths,ids,roster,6,24);
    assert(strcmp(q.choice,'flat') && strcmp(q.status,'RETAIN'));
    assert(isequal(q.failed_against,{'recent'}));
    paths{2}=2+truth;
    q=path_challenge(clock,truth,paths,ids,roster,6,24);
    assert(strcmp(q.choice,'adaptive') && strcmp(q.status,'PASS'));
    q=path_challenge(clock,truth,paths,ids,roster,6,24,3,true,0.5);
    assert(strcmp(q.status,'RETAIN'));
    paths{3}=truth; paths{3}(:,6)=2.3;
    q=path_challenge(clock,truth,paths,ids,roster,6,24);
    assert(strcmp(q.status,'RETAIN') && isequal(q.failed_against,{'recent'}));
    paths{2}=[];
    q=path_challenge(clock,truth,paths,ids,[roster;4 18],6,24);
    assert(strcmp(q.status,'UNSCORED') && isempty(q.comparisons));
    assert(isequal(q.missing_paths,[0 12 0]) && isequal(q.missing_records,[4 18]));
    q=path_challenge(zeros(0,5),zeros(0,6),{[],[],[]},ids,zeros(0,2),6,24);
    assert(strcmp(q.status,'UNSCORED') && isempty(q.comparisons));
    bad={@()path_challenge(clock,truth,paths,ids,roster,6,23), ...
         @()path_challenge(clock,truth,paths,ids,roster(2:end,:),6,24), ...
         @()path_challenge(clock,truth,paths,{'a','b','a'},roster,6,24), ...
         @()path_challenge(clock,truth,paths,ids,[roster;roster(1,:)],6,24), ...
         @()path_challenge(clock,truth,{truth,[],nan(12,6)},ids,roster,6,24)};
    for j=1:numel(bad)
        caught=false;
        try
            bad{j}();
        catch
            caught=true;
        end
        assert(caught);
    end
end
