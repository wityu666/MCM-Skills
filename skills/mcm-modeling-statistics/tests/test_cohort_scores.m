function test_cohort_scores()
t=[0;0;0;1;1;1;2;2;2];id=[1;2;3;1;2;3;1;2;3];
clock=[id,mod(id,2),t,t-1,t+1,t+2];roster=[id,t];
q=eye(3);q=q(id,:);p=.5*q+.5/3;
s=cohort_scores(clock,id,p,q,roster,[99,102],4);
assert(abs(s.baseline_loss-1/6)<1e-12 && s.candidate_loss==0);
assert(strcmp(s.status,'CONSISTENT_GAIN') && s.wins==3 && s.gains.without_group>0);
u=cohort_scores(clock,id,p,p,flipud(roster),99,4);
assert(strcmp(u.status,'RETAIN'));
small=clock; small(2,1:2)=[4,1];small(3,1:2)=[5,1];
z=cohort_scores(small,id,p,q,small(:,[1,3]),100,4);
assert(strcmp(z.status,'RETAIN') && isnan(z.gains.without_group));
failed=0;
for i=1:5
    a=clock;b=p;r=roster;dev=99;
    if i==1,dev=2;end
    if i==2,a(4,4)=2;end
    if i==3,r(1,1)=6;end
    if i==4,b(1,2)=NaN;end
    if i==5,a(:,5)=a(:,5)+1;end
    try
        cohort_scores(a,id,b,q,r,dev,4);
    catch
        failed=failed+1;
    end
end
assert(failed==5);
end
