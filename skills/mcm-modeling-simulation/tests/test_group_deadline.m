function test_group_deadline()
    a=zeros(3,1);
    q=group_deadline(a,[1 1 1],1,1,4);
    assert(q.limit==3 && isempty(q.scenarios{1}.failure));
    q=group_deadline(a,[1 1 1],1,1,4,true);
    assert(q.limit==2 && isequal(q.scenarios{1}.failure,[1;2;3]));
    q=group_deadline([0 1;2 0],[1;1],2,1,6);
    assert(q.limit==1 && q.scenarios{1}.finish==7);
    for n=1:8
        seq=(1:n)';
        x=mod(7*seq+5,12)/2;ids=mod(seq,3)+1;
        for wait=[false,true]
            z=group_deadline(x,ids,1.25,.75,7,wait);
            best=n;
            for mask=1:2^n-1
                at=find(bitget(mask,1:n));raw=zeros(size(at));
                for i=1:numel(at)
                    j=at(i); num=sum(ids(at)==ids(j) & (wait | at(:)<=j));
                    raw(i)=x(j)+num*1.25;
                end
                t=0;
                for v=sort(raw(:))'
                    t=max(t,v)+.75;
                end
                if t>7,best=min(best,numel(at)-1);end
            end
            assert(z.limit==best);
        end
    end
    for f={@()group_deadline(a,[1 1],1,1,4),@()group_deadline(a,[1 1 1],1,0,4), ...
           @()group_deadline(a,[1 1 1],1,1,4,2),@()group_deadline(a,[1 1 0],1,1,4)}
        threw=false;
        try
            f{1}();
        catch
            threw=true;
        end
        assert(threw);
    end
end
