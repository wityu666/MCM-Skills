function test_vote_replay()
    z=vote_replay([3 1],[.25 .75]);
    assert(z.share.exits==1 && z.rank.exits==1 && z.rank.save_exit==2);
    z=vote_replay([3 1],[.25 .75],.5,'judges');
    assert(z.share.exits==2 && z.rank.exits==2);
    a=vote_replay([8 10 4 7],[.1 .2 .4 .3;.4 .2 .1 .3],.5,'fans',2);
    assert(isequal(size(a.share.exits),[2 2]) && isempty(a.rank.save_exit));
    w=vote_replay([3 1 4 1],perms(1:4)/10);
    assert(isequal(w.judge_ranks,[2 3.5 1 3.5]));
    for j=1:4
        r=rank_support(w.judge_ranks,j);
        assert(r.last==sum(w.rank.exits==j));
    end
    failed=false;
    try
        vote_replay([1 2],[.5 .5]);
    catch e
        failed=strcmp(e.identifier,'vote_replay:shares');
    end
    assert(failed);
    disp('vote_replay passed');
end
