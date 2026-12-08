function [MskSet_MaskRCNN,optCell_final] = ParameterRevision_forMskSet(MskSet_MaskRCNN_All,optCell)
    optCell_final = optCell;
    MskSet_MaskRCNN = zeros(size(MskSet_MaskRCNN_All));
    AreaAll = zeros(size(MskSet_MaskRCNN_All,3),1);
    for idx = 1:size(MskSet_MaskRCNN_All,3)
        msk = MskSet_MaskRCNN_All(:,:,idx);
        msk = imfill(msk,'holes');       
        [BwLabel,Num] = bwlabel(msk);
        if Num~=1 && Num>0 
            Areatmp = zeros(Num,1);
            for i=1:Num
                [xtmp,~] = find(BwLabel==i);
                Areatmp(i,1) = length(xtmp);
            end
            maxInd = find(Areatmp==max(Areatmp));
            maxInd = maxInd(1);
            msk = double(BwLabel == maxInd);
        end
        AreaAll(idx,1) = sum(msk(:));
        MskSet_MaskRCNN(:,:,idx) = msk;
    end
        
    %% Parameter Revision
    AreaThr_low = prctile(AreaAll,50);
    AreaThr_high = prctile(AreaAll,80);    
    AreaIND = find(AreaAll>=AreaThr_low & AreaAll<=AreaThr_high);
    AreaTMP = AreaAll(AreaIND,:);
    if size(AreaTMP,1)>1
        meanArea = round(mean(AreaTMP));
    elseif size(AreaTMP,1)==1
        meanArea = round(AreaTMP);
    end
    minArea = floor(meanArea/3);
    maxArea = ceil(meanArea*3);
    bg_gaussian = ceil(sqrt(maxArea/pi))*3;
    
    optCell_final.cellidentification.maxarea = maxArea;
    optCell_final.cellidentification.minarea = minArea;
    optCell_final.cellidentification.meanarea = meanArea;
    optCell_final.cellidentification.bg_gaussian = bg_gaussian;
    optCell_final.generateVideo.filtersize = bg_gaussian;
    
end


