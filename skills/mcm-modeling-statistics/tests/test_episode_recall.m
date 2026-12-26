function test_episode_recall()
    t=[1 2 3 7]; p=[.5 .9 .5 .7]; y=[1 4 5 9];
    a=episode_recall(t,p,y,9,3,.5,1,5);
    assert(a.hits==2 && a.eligible==2 && a.alerts==4 && a.events==4);
    assert(isequal(a.matched,[1 4;7 9]) && a.recall==.5 && a.conditional_recall==1);
    b=episode_recall(t,p,y,9,3,.5,2,2);
    assert(isequal(b.issued,[1;3]));
    c=episode_recall(t,p,[],9,3,.5,1,0);
    assert(isnan(c.precision) && isnan(c.recall) && isnan(c.f1));
    fail=false;
    try
        episode_recall([1 1],[1 1],y,9,3,.5,1,4);
    catch e
        fail=strcmp(e.identifier,'episode_recall:clock');
    end
    assert(fail);
    disp('episode_recall passed');
end
