function test_rank_support()
    for tie={'fans','judges'}
        r=[4 2.5 2.5 1 5]; n=numel(r); p=perms(1:n);
        for i=1:n
            a=rank_support(r,i,tie{1});
            last=zeros(1,n); both=last;
            for j=1:size(p,1)
                rank2=p(j,:)';
                if strcmp(tie{1},'judges'), rank2=r'; end
                [~,seq]=sortrows([p(j,:)'+r',rank2]);
                pos=find(seq==i);
                t=p(j,i);
                last(t)=last(t)+(pos==n); both(t)=both(t)+(pos>=n-1);
            end
            assert(isequal(a.last_by_rank,last) && isequal(a.bottom_two_by_rank,both));
        end
    end
    b=rank_support(9.5*ones(1,18),1);
    assert(b.total==factorial(18) && b.last==factorial(17) && b.bottom_two==2*factorial(17));
    c=rank_support([1 2],1);
    assert(c.bottom_two==2);
    failed=false;
    try
        rank_support([1 2 3],0);
    catch e
        failed=strcmp(e.identifier,'rank_support:input');
    end
    assert(failed);
    disp('rank_support passed');
end
