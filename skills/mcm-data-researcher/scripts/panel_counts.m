function out = panel_counts(rows, expected, periods, threshold, dictionary)
%PANEL_COUNTS Audit one repeated denominator per observed entity and period.
% Rows: region, unit, period, category, count, denominator (integer codes).
% Map textual IDs bijectively upstream and retain the codebook. See panel.md.
    narginchk(4,5);
    fields = {rows,expected,periods,threshold};
    if nargin == 5
        fields{end+1} = dictionary;
    end
    for j = 1:numel(fields)
        q = fields{j};
        if ~isa(q,'double') || ~isreal(q) || isempty(q) || ~ismatrix(q) || ...
                any(~isfinite(q(:))) || any(q(:)<0 | q(:)>=flintmax | q(:)~=floor(q(:)))
            error('panel:values','Use nonempty arrays of exactly representable nonnegative integer doubles.');
        end
        if j > 1 && (~isvector(q) || numel(unique(q)) ~= numel(q))
            error('panel:roster','Rosters must be vectors of unique codes.');
        end
    end
    if size(rows,2)~=6 || ~isscalar(threshold) || any(diff(periods(:))<=0)
        error('panel:schema','Check the six columns, threshold and increasing period grid.');
    end
    periods = periods(:);
    if ~all(ismember(rows(:,3),periods))
        error('panel:time','A period falls outside the grid.');
    end
    if size(unique(rows(:,1:4),'rows'),1) ~= size(rows,1)
        error('panel:duplicate','Duplicate region-unit-period-category.');
    end
    [keys,~,ic] = unique(rows(:,1:3),'rows');
    num = accumarray(ic,rows(:,5));
    den = accumarray(ic,rows(:,6),[],@min);
    if any(den~=accumarray(ic,rows(:,6),[],@max)) || any(num>den)
        error('panel:coverage','Conflicting denominators or overlapping categories.');
    end
    if sum(den)>=flintmax
        error('panel:precision','Use integer-preserving aggregation for larger totals.');
    end
    out.cells = [keys,num,den];
    out.rows = size(rows,1);
    out.observed_cells = size(keys,1);
    out.numerator = sum(num);
    out.denominator = sum(den);
    out.recorded_ratio = NaN;
    out.zero_denominator_cells = sum(den==0);
    if out.denominator>0
        out.recorded_ratio = out.numerator/out.denominator;
    end
    observed = unique(keys(:,1));
    out.observed_regions = observed;
    out.expected_only = setdiff(expected(:),observed);
    out.observed_only = setdiff(observed,expected(:));
    out.dictionary_checked = nargin==5;
    out.dictionary_only = [];
    out.absent_from_dictionary = [];
    if out.dictionary_checked
        out.dictionary_only = setdiff(dictionary(:),observed);
        out.absent_from_dictionary = setdiff(observed,dictionary(:));
    end
    [units,~,uid] = unique(keys(:,1:2),'rows');
    out.units = size(units,1);
    out.unit_keys = units;
    out.periods = periods;
    out.threshold = threshold;
    out.missing_cells = out.units*numel(periods)-out.observed_cells;
    out.first = NaN(out.units,1);
    out.missing = cell(out.units,1);
    out.labels = cell(out.units,1);
    for j = 1:out.units
        keep = uid==j;
        absent = setdiff(periods,keys(keep,3));
        out.missing{j} = absent;
        evt = find(keep & num>=threshold,1);
        if isempty(evt)
            if isempty(absent)
                label = 'not_observed_by_end';
            else
                label = 'unresolved_gap';
            end
        else
            t = keys(evt,3);
            out.first(j) = t;
            if t==periods(1)
                label = 'already_at_entry';
            elseif any(absent<t)
                label = 'first_seen_after_gap';
            else
                label = 'first_seen_in_window';
            end
        end
        out.labels{j} = label;
    end
    out.status = 'CONSISTENT_ON_OBSERVED_UNITS';
    if out.missing_cells>0 || out.zero_denominator_cells>0 || ...
            ~isempty([out.expected_only;out.observed_only;out.dictionary_only;out.absent_from_dictionary])
        out.status = 'REVIEW';
    end
end
