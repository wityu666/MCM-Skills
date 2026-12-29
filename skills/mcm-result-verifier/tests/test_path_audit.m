function test_path_audit()
    [u,t]=ndgrid(1:3,0:7);
    p=[u(:) t(:)*4 1+(t(:)>=4)];
    rows=[p(:,1:2) repmat([2 3 1],24,1)];
    z=path_audit(p,flipud(rows),10,4);
    assert(strcmp(z.status,'DESCRIPTIVE_GAIN') && all(z.minimum==2));
    rows(:,4:5)=[5-4*(p(:,3)==2) 2*ones(24,1)];
    z=path_audit(p,rows,8,4);
    assert(strcmp(z.status,'SENSITIVE') && z.minimum(2)==-1);
    rows(p(:,1)==1,3:5)=repmat([0 NaN NaN],8,1);
    z=path_audit(p,rows,8,4);
    assert(strcmp(z.status,'INCOMPLETE_SUPPORT') && z.issued==16 && isnan(z.coverage(1,7)));
    rows(:,3:5)=repmat([1 NaN NaN],24,1);
    z=path_audit(p,rows,1000000000,4);
    assert(strcmp(z.status,'NO_SCORE') && z.absent_offsets==250000000 && isnan(z.equal_row_gain));
    rows(1,5)=0;
    rejected=false;
    try
        path_audit(p,rows,8,4);
    catch
        rejected=true;
    end
    assert(rejected);
end
